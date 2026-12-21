# KPI Definitions and Mathematical Formulas

This document defines every business, transactional, and association-rule metric used across the Python pipeline, Oracle SQL views, and Power BI dashboard. All implementations enforce identical basket definitions and filtering rules.

---

## 1. Transactional & Executive KPIs

| KPI Name | Formula | Business Definition | Notes / Granularity |
| :--- | :--- | :--- | :--- |
| **Total Transactions (Eligible Baskets)** | $\text{COUNT}(\text{DISTINCT } \text{InvoiceNo})$ | Total number of valid multi-item invoices (or cleaned invoices where specified) | Scope clearly separated between *All Cleaned Invoices* and *Eligible Multi-Item Baskets* ($\text{basket\_size} \ge 2$) |
| **Unique Customers** | $\text{COUNT}(\text{DISTINCT } \text{CustomerID})$ | Distinct registered customers in the cleaned dataset | Excludes rows where `CustomerID` is null |
| **Unique Products** | $\text{COUNT}(\text{DISTINCT } \text{StockCode})$ | Distinct valid retail SKUs present in the cleaned/eligible dataset | Excludes non-product service/adjustment codes |
| **Total Revenue** | $\sum (\text{Quantity} \times \text{UnitPrice})$ | Gross realized sales revenue across cleaned positive-quantity lines | Currency in GBP (£) per UCI Online Retail specification |
| **Average Basket Size** | $\frac{\text{COUNT}(\text{DISTINCT } (\text{InvoiceNo}, \text{StockCode}))}{\text{COUNT}(\text{DISTINCT } \text{InvoiceNo})}$ | Average number of distinct products per invoice/basket | Also tracked by total unit quantity per basket ($\frac{\sum \text{Quantity}}{\text{COUNT}(\text{DISTINCT } \text{InvoiceNo})}$) |
| **Average Order Value (AOV)** | $\frac{\text{Total Revenue}}{\text{Total Cleaned Invoices}}$ | Mean monetary value generated per valid invoice | Used for revenue and customer segmentation analysis |
| **Purchase Frequency** | $\frac{\text{Total Cleaned Invoices per Customer}}{\text{Unique Customers}}$ | Average number of distinct orders placed per customer | Measures repeat buying behavior |

---

## 2. Market Basket Analysis (Association Rule) Metrics

Let $N$ be the **Total Eligible Baskets** (distinct `InvoiceNo` values remaining after data cleaning, rare-product filtering, and single-item basket removal, i.e., baskets with $\ge 2$ distinct products). Let $A$ and $B$ be non-empty disjoint itemsets ($A \cap B = \emptyset$).

### 2.1 Support
Measures how frequently an itemset appears in all eligible baskets:
$$\text{Support}(A) = \frac{\text{Count of baskets containing } A}{N}$$
$$\text{Support}(A \cup B) = \frac{\text{Count of baskets containing both } A \text{ and } B}{N}$$

- **Interpretation**: A support of `0.03` means the product(s) appear together in `3%` of all eligible baskets.
- **Role**: Filters out rare, noisy co-occurrences using `MIN_SUPPORT`.

### 2.2 Confidence
Measures the conditional probability that itemset $B$ is purchased given that itemset $A$ is already in the basket:
$$\text{Confidence}(A \rightarrow B) = P(B \mid A) = \frac{\text{Support}(A \cup B)}{\text{Support}(A)} = \frac{\text{Count of baskets containing both } A \text{ and } B}{\text{Count of baskets containing } A}$$

- **Directionality**: Asymmetric ($\text{Confidence}(A \rightarrow B) \ne \text{Confidence}(B \rightarrow A)$ in general).
- **Caveat**: High confidence can occur simply because consequent $B$ is universally popular, even if $A$ and $B$ are independent.

### 2.3 Lift
Measures how much more likely $B$ is purchased when $A$ is purchased compared to $B$'s baseline purchase rate:
$$\text{Lift}(A \rightarrow B) = \frac{\text{Confidence}(A \rightarrow B)}{\text{Support}(B)} = \frac{\text{Support}(A \cup B)}{\text{Support}(A) \times \text{Support}(B)}$$

- **Interpretation**:
  - $\text{Lift} > 1$: Positive association ($A$ and $B$ co-occur more often than expected by chance).
  - $\text{Lift} = 1$: Statistical independence ($A$ and $B$ have no association).
  - $\text{Lift} < 1$: Negative association / substitution ($A$ and $B$ co-occur less often than by chance).
- **Important Caveat**: High Lift does **not** imply high sales volume; niche items bought together a few times can exhibit very high Lift despite low Support.

### 2.4 Supplementary Rule Quality Metrics
- **Leverage**: $\text{Support}(A \cup B) - \text{Support}(A) \times \text{Support}(B)$ (absolute difference from independence).
- **Conviction**: $\frac{1 - \text{Support}(B)}{1 - \text{Confidence}(A \rightarrow B)}$ (measures implication strength; $\infty$ when $\text{Confidence} = 1$).
- **Pair Co-occurrence Count**: $\text{COUNT}(\text{DISTINCT } \text{InvoiceNo})$ containing both Product $A$ and Product $B$ (with canonical ordering $A < B$ in SQL self-joins to avoid reverse duplicates and self-pairs).

---

## 3. Data Quality Metrics
- **Original Row Count**: Total raw records loaded from `Online Retail.xlsx` / CSV.
- **Cleaned Row Count**: Records remaining after applying all deterministic quality filters.
- **Eligible Basket Count ($N$)**: Distinct `InvoiceNo` with $\ge 2$ distinct valid products after rare-product filtering.
- **Total Frequent Itemsets**: Count of itemsets passing `MIN_SUPPORT`.
- **Total Association Rules**: Count of directed rules $(A \rightarrow B)$ passing `MIN_SUPPORT`, `MIN_CONFIDENCE`, and `MIN_LIFT` (with $A \cap B = \emptyset$).

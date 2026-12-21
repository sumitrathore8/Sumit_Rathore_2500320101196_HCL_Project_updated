# Market Basket Analysis: Retail Product Association and Customer Purchasing Pattern Intelligence

An end-to-end data engineering, statistical mining, relational warehousing, and business intelligence project analyzing **541,909 genuine retail transactions** from the UCI Online Retail dataset using **Python (Pandas, Mlxtend, Matplotlib, Seaborn)**, **Oracle SQL Star Schema**, and **Microsoft Power BI Desktop**.

---

## 1. Project Introduction & Problem Statement

Retailers and e-commerce platforms capture detailed transaction logs, yet standard sales reports only answer *what* sells—not *which products are bought together inside the same shopping basket*. This project builds a reproducible Market Basket Intelligence System that:
- Audits and cleans raw transactional data with complete row-level transparency.
- Discovers frequent product itemsets and association rules (**Support**, **Confidence**, **Lift**) using the **Apriori algorithm**.
- Models cleaned transactions into an **Oracle SQL Star Schema** (`DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_DATE`, `FACT_TRANSACTION`) and computes product pairs via deterministic **SQL self-joins**.
- Cross-validates Python and SQL outputs to guarantee zero discrepancy in pair counts and KPI formulas.
- Delivers interactive executive, association, customer, and item-level analytics for **Microsoft Power BI Desktop**.

See [documentation/problem_statement.md](documentation/problem_statement.md) for the full business specification.

---

## 2. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Data Engineering & ML** | Python 3.14, Pandas, NumPy, Mlxtend (`apriori`, `association_rules`), OpenPyXL |
| **Visualization & Notebooks** | Matplotlib, Seaborn, Jupyter Notebook (`nbconvert` / JupyterLab) |
| **Relational Data Warehouse** | Oracle Database, Oracle SQL, Oracle SQL Developer |
| **Business Intelligence** | Microsoft Power BI Desktop (DAX, Star Schema, Custom Theme JSON) |
| **Development & Versioning** | VS Code, Git & GitHub |

---

## 3. Dataset Source

- **Dataset**: [UCI Machine Learning Repository — Online Retail Dataset (ID: 352)](https://archive.ics.uci.edu/dataset/352/online+retail)
- **Scope**: Genuine UK-based non-store online retail transactions occurring between `2010-12-01` and `2011-12-09`.
- **Raw Volume**: `541,909` rows × `8` columns (`InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`).
- **Placement**: `data/raw/Online Retail.xlsx` (automatically downloaded during pipeline setup; never fabricated or synthetic).

---

## 4. System Architecture & Star Schema

```mermaid
flowchart LR
    A["Raw UCI Dataset<br/>data/raw/Online Retail.xlsx"] --> B["Python Cleaning Pipeline<br/>python/data_cleaning.py"]
    B --> C["Cleaned & Basket CSVs<br/>data/processed/"]
    B --> D["Star Schema Exports<br/>data/output/"]
    B --> E["Data Quality Audit<br/>reports/data_quality_report.csv"]
    C --> F["Apriori & Pair Analysis<br/>python/association_rules.py<br/>python/pair_analysis.py"]
    D --> G["Oracle SQL Warehouse<br/>sql/01..07_*.sql"]
    F --> H["Cross-Validation Engine<br/>python/validation.py"]
    G --> H
    F --> I["Power BI Dashboard<br/>4 Report Pages & DAX"]
    G --> I
```

### Oracle Star Schema
- **Dimension Tables**: `DIM_PRODUCT` (`PK: STOCK_CODE`), `DIM_CUSTOMER` (`PK: CUSTOMER_ID`), `DIM_DATE` (`PK: DATE_KEY`)
- **Fact Table**: `FACT_TRANSACTION` (`PK: TRANSACTION_SK`, `UNIQUE: (INVOICE_NO, STOCK_CODE)`, Foreign Keys to all three dimensions)

See [documentation/database_schema.md](documentation/database_schema.md) for the full ER diagram, constraints, and index definitions.

---

## 5. KPI Definitions

Let $N = 17,040$ be the total **Eligible Multi-Item Baskets** (invoices with $\ge 2$ distinct non-rare valid products):

- **Support**: $\text{Support}(A \cup B) = \frac{\text{Baskets containing } A \text{ and } B}{N}$
- **Confidence**: $\text{Confidence}(A \rightarrow B) = \frac{\text{Support}(A \cup B)}{\text{Support}(A)}$
- **Lift**: $\text{Lift}(A \rightarrow B) = \frac{\text{Confidence}(A \rightarrow B)}{\text{Support}(B)}$

Full formulas for transactional, customer, and rule-quality KPIs are documented in [documentation/kpi_definitions.md](documentation/kpi_definitions.md).

---

## 6. Project Directory Structure

```text
market-basket-analysis/
├── data/
│   ├── raw/                  # Original UCI Online Retail.xlsx
│   ├── processed/            # cleaned_transactions.csv, eligible_transactions.csv, basket_level.csv
│   └── output/               # dim_product.csv, dim_customer.csv, dim_date.csv, fact_transaction.csv, product_frequency.csv, product_pairs_all.csv
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_market_basket_analysis.ipynb
│   └── 04_results_validation.ipynb
├── python/
│   ├── config.py
│   ├── data_cleaning.py
│   ├── pair_analysis.py
│   ├── association_rules.py
│   └── validation.py
├── sql/
│   ├── 01_create_tables.sql
│   ├── 02_load_data.sql
│   ├── 03_data_validation.sql
│   ├── 04_transaction_analysis.sql
│   ├── 05_product_pair_analysis.sql
│   ├── 06_create_views.sql
│   └── 07_top_10_pairs.sql
├── powerbi/
│   └── dashboard_assets/     # dax_measures.dax, powerbi_theme.json, powerbi_setup_guide.md
├── reports/
│   ├── data_quality_report.csv
│   ├── frequent_itemsets.csv
│   ├── association_rules.csv
│   ├── top_10_pairs.csv
│   └── validation_report.csv
├── documentation/
│   ├── problem_statement.md
│   ├── kpi_definitions.md
│   ├── database_schema.md
│   ├── methodology.md
│   ├── insights_summary.md
│   └── demo_video_script.md
├── screenshots/              # Generated Python analytical charts
├── demo/                     # Demo video recording plan & narration script
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 7. Installation & Python Execution Instructions

### Prerequisites
- Python 3.10+
- Ensure `Online Retail.xlsx` is present in `data/raw/` (if downloading manually, download from the [UCI Online Retail page](https://archive.ics.uci.edu/dataset/352/online+retail) and extract `Online Retail.xlsx` into `data/raw/`).

### Setup & Pipeline Execution
```powershell
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Run Data Cleaning, Auditing, and Star Schema CSV Export
python -m python.data_cleaning

# 3. Compute Canonical Product Pairs & Top 10 Pairs
python -m python.pair_analysis

# 4. Run Apriori Mining, Association Rules, and Charts
python -m python.association_rules

# 5. Run Cross-System Validation Suite
python -m python.validation
```

---

## 8. Oracle Database Setup & SQL Execution Order

Open **Oracle SQL Developer** (or `sqlplus`) connected to your Oracle schema and run the scripts in exact numerical order:

1. `sql/01_create_tables.sql` — Creates `DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_DATE`, `FACT_TRANSACTION`, constraints, and self-join indexes.
2. **Load Data** — Import `data/output/dim_product.csv`, `dim_customer.csv`, `dim_date.csv`, and `fact_transaction.csv` via SQL Developer **Import Data...**, SQL*Loader, or `STG_CLEANED_TRANSACTION` + `sql/02_load_data.sql`.
3. `sql/03_data_validation.sql` — Verifies zero duplicate `(INVOICE_NO, STOCK_CODE)` rows, zero orphan foreign keys, and exact basket flag consistency.
4. `sql/04_transaction_analysis.sql` — Runs executive KPIs, monthly trends, product frequency, basket size distribution, and customer segments.
5. `sql/05_product_pair_analysis.sql` — Executes the deterministic self-join (`a.INVOICE_NO = b.INVOICE_NO AND a.STOCK_CODE < b.STOCK_CODE`) to prevent self-pairs, reversed pairs, and line-level inflation.
6. `sql/06_create_views.sql` — Creates 7 analytical views (`VW_EXECUTIVE_KPI`, `VW_PRODUCT_PAIR_METRICS`, `VW_TOP_10_PAIRS`, `VW_MONTHLY_TRENDS`, `VW_CUSTOMER_SUMMARY`, `VW_PRODUCT_PERFORMANCE`, `VW_BASKET_SIZE_DIST`).
7. `sql/07_top_10_pairs.sql` — Outputs the Top 10 product pairs with Support, Confidence, and Lift.

*(Optional)* To include live Oracle Database querying in `python/validation.py`, set `ORACLE_USER`, `ORACLE_PASSWORD`, and `ORACLE_DSN` environment variables before running `python -m python.validation`.

---

## 9. Power BI Dashboard & Visualizations

> **Manual Step Required for `.pbix` Binary**: Microsoft Power BI Desktop is not installed in this headless automation environment, so `powerbi/Market_Basket_Analysis.pbix` has not yet been compiled into a binary file. Complete Power BI assets—including [powerbi/dashboard_assets/dax_measures.dax](powerbi/dashboard_assets/dax_measures.dax), [powerbi/dashboard_assets/powerbi_theme.json](powerbi/dashboard_assets/powerbi_theme.json), and the 4-page build & refresh instructions in [powerbi/dashboard_assets/powerbi_setup_guide.md](powerbi/dashboard_assets/powerbi_setup_guide.md)—are ready to assemble in Power BI Desktop in under 10 minutes.

### Generated Analytical Visuals (`screenshots/`)
| Top 15 Products | Top 10 Co-Purchased Pairs |
| :---: | :---: |
| ![Top 15 Products](screenshots/01_top_15_products.png) | ![Top 10 Pairs](screenshots/02_top_10_product_pairs.png) |

| Support vs Confidence vs Lift | Product Association Lift Heatmap |
| :---: | :---: |
| ![Support Confidence Lift](screenshots/03_support_confidence_lift_scatter.png) | ![Association Heatmap](screenshots/04_product_association_heatmap.png) |

---

## 10. Key Results & Findings (Actual Execution Output)

### Data Cleaning Summary ([reports/data_quality_report.csv](reports/data_quality_report.csv))
| Metric | Count |
| :--- | ---: |
| Original Raw Dataset Rows | **541,909** |
| Missing Description Removed | 1,454 |
| Missing CustomerID Removed | 133,626 |
| Cancelled Invoices (`C*`) Removed | 8,905 |
| Invalid/Zero UnitPrice Removed | 40 |
| Invalid/Non-Product Records (`POST`, `DOT`, `M`, etc.) Removed | 1,547 |
| Exact Duplicate Lines Removed | 5,187 |
| Same-Invoice Duplicate SKUs Consolidated | 4,824 |
| **Final Cleaned Transaction Lines** | **386,326** |
| **Total Cleaned Invoices** | **18,402** |
| Single-Item Baskets (`BasketSize = 1`) | 1,315 |
| Rare Products (`< 20` Baskets) | 1,165 (of 3,659 SKUs) |
| **Eligible Multi-Item Baskets ($N$)** | **17,040** |

### Executive KPIs & Mining Totals
- **Unique Customers**: `4,334` | **Unique Valid Products**: `3,659` (`2,494` non-rare)
- **Total Realized Revenue**: `£8,737,227.64` | **Average Order Value (AOV)**: `£474.80`
- **Average Basket Size**: `20.99` items/invoice (`22.59` items across eligible multi-item baskets)
- **Purchase Frequency**: `4.25` orders per customer
- **Frequent Itemsets (`min_support = 0.015`)**: `558` (`405` 1-itemsets, `138` 2-itemsets, `15` 3-itemsets)
- **Association Rules (`min_confidence = 0.30`, `min_lift = 1.20`)**: `278`

### Top 5 Product Pairs ([reports/top_10_pairs.csv](reports/top_10_pairs.csv))
1. `JUMBO BAG PINK POLKADOT` + `JUMBO BAG RED RETROSPOT` — **546** baskets | Support `3.20%` | Lift `6.76`
2. `GREEN REGENCY TEACUP AND SAUCER` + `ROSES REGENCY TEACUP AND SAUCER` — **541** baskets | Support `3.17%` | Lift `17.10`
3. `ALARM CLOCK BAKELIKE GREEN` + `ALARM CLOCK BAKELIKE RED` — **530** baskets | Support `3.11%` | Lift `13.13`
4. `LUNCH BAG RED RETROSPOT` + `LUNCH BAG PINK POLKADOT` — **523** baskets | Support `3.07%` | Lift `7.44`
5. `LUNCH BAG RED RETROSPOT` + `LUNCH BAG SUKI DESIGN` — **519** baskets | Support `3.05%` | Lift `6.58`

See [documentation/insights_summary.md](documentation/insights_summary.md) for deep strategic insights and causation vs. correlation caveats.

---

## 11. SQL vs. Python Validation ([reports/validation_report.csv](reports/validation_report.csv))

| Check ID | Validation Check | Status | Difference |
| :--- | :--- | :---: | ---: |
| `VAL-01` | Fact Table `(INVOICE_NO, STOCK_CODE)` Uniqueness | **PASS** | `0` |
| `VAL-02` | Eligible Basket Count Consistency (Python vs. Star Schema) | **PASS** | `0` |
| `VAL-03` | Zero Rare Products & Zero Single-Item Baskets in Eligible Set | **PASS** | `0` |
| `VAL-04` | No Self-Pairs or Reversed Duplicate Pairs in Top 10 | **PASS** | `0` |
| `VAL-05` | Python Apriori 2-Itemsets (138) vs. SQL Self-Join Pair Counts (138) | **PASS** | `0` |
| `VAL-06` | Top 10 Product Pairs Parity (Python vs. SQL Self-Join) | **PASS** | `0` |
| `VAL-07` | Support Formula Accuracy | **PASS** | `0.0` |
| `VAL-08` | Confidence Formula Accuracy | **PASS** | `0.0` |
| `VAL-09` | Lift Formula Accuracy | **PASS** | `0.000004` |
| `VAL-10` | Live Oracle Database Execution | **SKIPPED** | `N/A` *(pending local Oracle DSN)* |

---

## 12. Limitations & Future Improvements

### Limitations
- **Guest Transactions Excluded**: `135,080` raw rows missing `CustomerID` were removed to maintain Star Schema referential integrity with `DIM_CUSTOMER`.
- **Single-Country Skew & Wholesale Mix**: The dataset is predominantly UK-based and includes small-business/wholesale buyers alongside retail consumers.
- **Static Thresholding**: A single `min_support = 0.015` favors popular SKUs; lower-support niche bundles require category-specific thresholds.

### Future Improvements
- Implement **FP-Growth** (`mlxtend.frequent_patterns.fpgrowth`) benchmarking against Apriori for lower support thresholds (`0.005`).
- Add **RFM (Recency, Frequency, Monetary)** customer segmentation to mine separate association rules for VIP wholesale buyers vs. retail shoppers.
- Build a **FastAPI / Streamlit** real-time cart recommendation microservice backed by Oracle `VW_PRODUCT_PAIR_METRICS`.

# Problem Statement

## 1. Business Context
Modern retail and e-commerce organizations generate large volumes of point-of-sale (POS) and online order transaction logs. While descriptive sales dashboards reveal *which* products sell the most or *how much* revenue is generated, they rarely uncover **co-purchasing relationships**—how the purchase of one item relates to the likelihood of purchasing another item in the same shopping basket.

Without empirical association intelligence, retailers face several operational limitations:
- Missed **cross-selling and upselling** opportunities on product detail pages and shopping carts.
- Suboptimal **product bundling**, promotional discounts, and catalog/aisle placement.
- Ineffective **recommendation engines** that rely solely on global popularity rather than basket context.
- Data quality blind spots where cancelled orders, returns, missing identifiers, and non-product service charges distort analytical metrics.

## 2. Project Title
**Market Basket Analysis: Retail Product Association and Customer Purchasing Pattern Intelligence**

## 3. Problem Definition
Given historical online retail transaction records (`InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`), design and validate a reproducible, end-to-end analytics pipeline that:
1. Audits and cleans raw retail transaction logs while transparently documenting every removed record and business rule.
2. Mines frequent product itemsets and association rules using the **Apriori algorithm** across eligible multi-item baskets.
3. Models the cleaned analytical dataset in an **Oracle SQL star schema** (`DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_DATE`, `FACT_TRANSACTION`) and computes product pair co-occurrences using deterministic **SQL self-joins**.
4. Cross-validates Python-generated metrics (Support, Confidence, Lift, and product pair counts) against Oracle SQL computations to ensure 100% analytical parity.
5. Surfaces executive, product association, customer behavior, and item-level insights in an interactive **Microsoft Power BI Desktop** dashboard.

## 4. Key Stakeholders & Objectives
- **Merchandising & Category Managers**: Identify complementary product pairs for bundling and shelf/page co-placement.
- **E-commerce Product & Marketing Teams**: Power "Frequently Bought Together" recommendations and targeted cross-sell campaigns.
- **Data Engineering & Analytics Teams**: Maintain a single source of truth across Python ML workflows, Oracle SQL data warehouse views, and Power BI reporting.

## 5. Scope & Constraints
- **Dataset**: Genuine transactional data from the UCI Online Retail Dataset (no fabricated or synthetic transactions).
- **Transaction Granularity**: A basket is uniquely defined at the `InvoiceNo` level after removing cancellations, negative quantities, missing keys, non-product codes, and duplicate lines; association mining targets multi-item baskets (`basket_size >= 2`).
- **Statistical Rigor**: Distinguish statistical association (`Lift > 1`) from causation and high sales volume.

# Methodology: End-to-End Market Basket Analysis

## 1. Architecture Pipeline
The system is structured into five reproducible stages that enforce identical business definitions across Python, Oracle SQL, and Power BI:

1. **Data Acquisition (`data/raw/`)**
   - Uses the genuine **UCI Online Retail Dataset** (`Online Retail.xlsx`), covering UK-based online retail transactions from December 2010 to December 2011.
2. **Data Auditing & Cleaning (`python/data_cleaning.py`)**
   - Explicitly tracks row counts before and after every cleaning rule in `reports/data_quality_report.csv`.
   - Produces:
     - `data/processed/cleaned_transactions.csv`: Line-level cleaned transactions (unique per `InvoiceNo`, `StockCode`).
     - `data/processed/eligible_transactions.csv`: Transactions belonging to multi-item baskets (`basket_size >= 2`) after rare-product filtering.
     - `data/processed/basket_level.csv`: Basket-level summary (`InvoiceNo`, `CustomerID`, `InvoiceDate`, `Country`, `BasketSize`, `TotalQuantity`, `BasketRevenue`, `IsEligibleBasket`).
     - Star schema load CSVs (`dim_product.csv`, `dim_customer.csv`, `dim_date.csv`, `fact_transaction.csv`) in `data/output/` for Oracle SQL*Loader / external tables / Power BI.
3. **Association Rule Mining (`python/association_rules.py` & `python/pair_analysis.py`)**
   - Encodes eligible baskets (`InvoiceNo` × `StockCode` binary incidence matrix).
   - Runs `mlxtend.frequent_patterns.apriori` with configurable `MIN_SUPPORT`.
   - Generates rules via `mlxtend.frequent_patterns.association_rules` with configurable `MIN_CONFIDENCE` and `MIN_LIFT`.
   - Filters out any degenerate or identical-item rules and exports `frequent_itemsets.csv`, `association_rules.csv`, `top_10_pairs.csv`, and `product_pairs_all.csv`.
4. **Oracle SQL Warehouse & Self-Join Analysis (`sql/*.sql`)**
   - Loads the star schema (`01_create_tables.sql`, `02_load_data.sql`) and runs validation (`03_data_validation.sql`).
   - Computes exact product pair co-occurrences via a deterministic self-join (`a.STOCK_CODE < b.STOCK_CODE` on `a.INVOICE_NO = b.INVOICE_NO`) in `05_product_pair_analysis.sql` and `07_top_10_pairs.sql`.
5. **Cross-System Validation (`python/validation.py`)**
   - Independently simulates/executes the exact SQL self-join logic (and connects to Oracle if available) and compares pair counts, Support, Confidence, Lift, and basket totals against `mlxtend` outputs.
   - Outputs `reports/validation_report.csv` with explicit `PASS`/`FAIL` status per assertion.

---

## 2. Deterministic Cleaning Rules
Every cleaning step is logged rather than silently dropping records:
1. **Missing `InvoiceNo` or `StockCode`**: Dropped because basket and item keys are mandatory.
2. **Cancelled Transactions**: `InvoiceNo` starting with `'C'` (credit notes/cancellations) are removed.
3. **Invalid `Quantity` (`<= 0`) or `UnitPrice` (`<= 0`)**: Returns, damaged write-offs, and zero-priced adjustments are removed.
4. **Missing `CustomerID`**: Removed so customer-level dimensions and behavioral analytics remain consistent across Python, SQL, and Power BI.
5. **Invalid / Non-Product `StockCode`**: Administrative or non-merchandise codes (`POST`, `D`, `DOT`, `M`, `BANK CHARGES`, `PADS`, `C2`, `AMAZONFEE`, `S`, `B`, `CRUK`, `TEST...`) are removed.
6. **Missing or Non-Product `Description`**: Rows with null descriptions or invalid adjustment descriptions (`?`, `check`, `damaged`, `lost`, etc.) are removed; multiple descriptions per `StockCode` are canonicalized to the mode description.
7. **Exact Duplicate Lines & Same-Invoice Duplicate SKUs**: Exact duplicates are dropped; multiple lines for the same `(InvoiceNo, StockCode)` are aggregated (`Quantity` summed, `LineTotal` summed, weighted `UnitPrice` computed) so one basket never counts the same SKU twice.
8. **Rare Products**: Products appearing in fewer than `MIN_PRODUCT_BASKETS` distinct invoices (default `20` baskets, configurable in `config.py`) are flagged (`IS_RARE_PRODUCT = 1`) and excluded from eligible market basket mining to avoid noisy spurious rules with inflated lift.
9. **Single-Item Baskets**: Baskets with only 1 distinct valid product (`basket_size < 2`) cannot form product pairs and are excluded from the eligible basket universe $N$ used in Support/Confidence/Lift, while retained in `cleaned_transactions.csv` and `FACT_TRANSACTION` with `IS_ELIGIBLE_BASKET = 0` for total revenue and executive KPIs.

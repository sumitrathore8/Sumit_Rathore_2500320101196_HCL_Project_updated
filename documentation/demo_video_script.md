# Demo Video Recording Plan & Script (5–7 Minutes)

## 1. Recording Plan & Technical Setup
- **Target Duration**: 5–7 minutes (ideal for B.Tech CSE viva, technical evaluation, and portfolio showcase).
- **Resolution & Audio**: 1920×1080 (1080p) at 30fps; clear microphone audio; dark or high-contrast IDE/terminal font (>= 14pt).
- **Tools to Have Open Before Recording**:
  1. **VS Code** showing the `market-basket-analysis` workspace tree and `python/` + `sql/` files.
  2. **Terminal (PowerShell)** in project root ready to run the pipeline and validation commands.
  3. **JupyterLab / Notebook** showing `03_market_basket_analysis.ipynb` with rendered plots.
  4. **Oracle SQL Developer** (connected to Oracle XE / Free PDB) with `05_product_pair_analysis.sql` and `07_top_10_pairs.sql` open.
  5. **Power BI Desktop** (built from `powerbi/dashboard_assets/powerbi_setup_guide.md`) or exported charts in `screenshots/`.

---

## 2. Scene-by-Scene Script

### Scene 1: Introduction & Problem Statement (0:00 – 0:50)
- **Visual**: Show `README.md` title and system architecture diagram.
- **Narration**:
  > "Hello, I'm presenting my end-to-end data engineering and analytics project: **Market Basket Analysis: Retail Product Association and Customer Purchasing Pattern Intelligence**. Retailers often track *what* sells best, but miss *which items sell together* inside the same shopping basket. Using the genuine UCI Online Retail dataset (541,909 raw transactions), this project combines a Python Apriori pipeline, an Oracle SQL Star Schema with deterministic self-joins, cross-system validation, and a four-page Power BI intelligence dashboard."

### Scene 2: Data Auditing & Cleaning Pipeline (0:50 – 1:55)
- **Visual**: Open `python/data_cleaning.py` and `reports/data_quality_report.csv` in VS Code; run `python -m python.data_cleaning` (or show its output).
- **Narration**:
  > "Real-world retail logs are noisy. In `python/data_cleaning.py`, instead of silently dropping records, we audit every filter step in `data_quality_report.csv`. Starting from 541,909 raw rows, we remove missing `Description` and `CustomerID` records, cancelled invoices starting with `'C'`, negative quantities, zero prices, non-product service codes like `POST` and `DOT`, and exact duplicates. Crucially, we aggregate duplicate `(InvoiceNo, StockCode)` lines so one SKU is never double-counted in a basket, flag rare products, and isolate single-item baskets, leaving 17,040 eligible multi-item baskets."

### Scene 3: Apriori Market Basket Analysis in Python (1:55 – 3:05)
- **Visual**: Show `python/association_rules.py`, `notebooks/03_market_basket_analysis.ipynb`, and open `screenshots/02_top_10_product_pairs.png` and `screenshots/04_product_association_heatmap.png`.
- **Narration**:
  > "Next, `association_rules.py` builds a sparse basket-by-product matrix and runs `mlxtend`'s Apriori algorithm with configurable Support, Confidence, and Lift thresholds. Support measures how often an itemset appears in eligible baskets; Confidence measures conditional purchase probability $P(B \mid A)$; and Lift measures association strength above random chance. Here in our charts, we can clearly see the Top 10 co-purchased pairs—such as complementary teacup-and-saucer sets and jumbo bag pairings—along with our Support-Confidence-Lift scatter plot and Association Lift heatmap."

### Scene 4: Oracle SQL Star Schema & Self-Join Parity (3:05 – 4:25)
- **Visual**: Show `documentation/database_schema.md` ER diagram, `sql/01_create_tables.sql`, and `sql/05_product_pair_analysis.sql`. Run `python -m python.validation` and open `reports/validation_report.csv`.
- **Narration**:
  > "For enterprise warehousing, we modeled a Kimball Star Schema in Oracle SQL (`DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_DATE`, and `FACT_TRANSACTION`) with a unique constraint on `(INVOICE_NO, STOCK_CODE)`. In `05_product_pair_analysis.sql`, we use a SQL self-join with `a.STOCK_CODE < b.STOCK_CODE` to eliminate self-pairs and reversed duplicates. Then `validation.py` cross-checks every frequent 2-itemset, Top 10 pair count, and Support/Confidence/Lift formula between Python and SQL—achieving zero discrepancy (`PASS`) across all verified checks."

### Scene 5: Power BI Dashboard & Business Insights (4:25 – 5:45)
- **Visual**: Walk through the 4 Power BI report pages (`Executive Overview`, `Product Association Analysis`, `Customer and Transaction Analysis`, `Product Insights`) and `documentation/insights_summary.md`.
- **Narration**:
  > "In Power BI, our four-page dashboard turns these rules into decisions: Page 1 tracks executive KPIs, Page 2 surfaces Top 10 pairs and the Lift matrix, Page 3 analyzes monthly trends and basket sizes, and Page 4 enables product-level drill-through for cross-selling. Importantly, as documented in `insights_summary.md`, we distinguish statistical association from causation and remember that high Lift can occur on niche pairs rather than high-volume bestsellers."

### Scene 6: Conclusion (5:45 – 6:10)
- **Visual**: Return to `README.md` and project directory tree.
- **Narration**:
  > "All code, Oracle SQL scripts, notebooks, validation reports, and Power BI assets are reproducible and version-controlled in this repository. Thank you for watching!"

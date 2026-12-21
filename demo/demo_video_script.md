# Demo Video Recording Plan & Script (5–7 Minutes)

## 1. Recording Plan & Technical Setup
- **Target Duration**: 5–7 minutes (academic evaluation, HCL project review, and portfolio showcase).
- **Resolution & Audio**: 1920×1080 (1080p) at 30fps; clear microphone audio; readable IDE/terminal font (>= 14pt).
- **Tools to Open Before Recording**:
  1. **VS Code** showing the project repository and `python/` + `sql/` modules.
  2. **PowerShell Terminal** in project root ready to execute `python -m python.validation`.
  3. **Jupyter Notebook** showing `notebooks/03_market_basket_analysis.ipynb` with rendered plots.
  4. **Oracle SQL Developer** with `sql/05_product_pair_analysis.sql` and `sql/07_top_10_pairs.sql`.
  5. **Power BI Desktop** (built following `powerbi/dashboard_assets/powerbi_setup_guide.md`) or charts in `screenshots/`.

---

## 2. Scene-by-Scene Narration Script

### Scene 1: Introduction & Problem Statement (0:00 – 0:50)
- **Visual**: Show `README.md` architecture diagram and project overview.
- **Narration**:
  > "Hello, I'm presenting my HCL academic project: **Market Basket Analysis – Retail and E-commerce Product Association Intelligence System**. Retailers often track what sells best, but miss which products are bought together inside the same shopping basket. Using the genuine UCI Online Retail dataset (541,909 raw transactions), this system combines a Python Apriori pipeline, an Oracle SQL Star Schema with deterministic self-joins, automated cross-validation, and a four-page Power BI dashboard design."

### Scene 2: Data Auditing & Cleaning Pipeline (0:50 – 1:55)
- **Visual**: Open `python/data_cleaning.py` and `reports/data_quality_report.csv`.
- **Narration**:
  > "Real-world retail logs require transparent auditing. Starting from 541,909 raw rows, `data_cleaning.py` logs every filter step in `data_quality_report.csv`: removing missing descriptions and customer IDs, cancelled invoices starting with `'C'`, zero/negative unit prices, non-product codes like `POST` and `DOT`, and exact duplicates. It also consolidates same-invoice duplicate SKUs so one basket never double-counts a product, flags rare products under 20 baskets, and isolates single-item baskets, resulting in 17,040 eligible multi-item baskets."

### Scene 3: Apriori Market Basket Analysis (1:55 – 3:05)
- **Visual**: Show `python/association_rules.py`, `notebooks/03_market_basket_analysis.ipynb`, and `screenshots/02_top_10_product_pairs.png` + `04_product_association_heatmap.png`.
- **Narration**:
  > "Using `mlxtend`'s Apriori algorithm at `min_support = 0.015`, `min_confidence = 0.30`, and `min_lift = 1.20`, we discovered 558 frequent itemsets and 278 association rules. Our Top 10 pairs reveal strong cross-selling clusters such as Jumbo Bag variants (`546` baskets, Lift `6.76`), Regency Teacup sets (`541` baskets, Lift `17.10`), and Bakelike Alarm Clocks (`530` baskets, Lift `13.13`)."

### Scene 4: Oracle SQL Star Schema & Cross-Validation (3:05 – 4:25)
- **Visual**: Show `documentation/database_schema.md`, `sql/01_create_tables.sql`, `sql/05_product_pair_analysis.sql`, and run `python -m python.validation`.
- **Narration**:
  > "In Oracle SQL, we modeled `DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_DATE`, and `FACT_TRANSACTION` with a unique constraint on `(INVOICE_NO, STOCK_CODE)`. Our self-join query uses `a.STOCK_CODE < b.STOCK_CODE` to eliminate self-pairs and reversed duplicates. Running `python -m python.validation` confirms zero discrepancy (`PASS`) across all 138 frequent 2-itemsets, Top 10 pairs, and Support/Confidence/Lift formulas."

### Scene 5: Power BI Dashboard & Business Takeaways (4:25 – 5:45)
- **Visual**: Walk through `powerbi/dashboard_assets/powerbi_setup_guide.md` and `documentation/insights_summary.md`.
- **Narration**:
  > "Our four-page Power BI specification covers Executive Overview, Product Association Analysis, Customer and Transaction Analysis, and Product Insights with item drill-through. Finally, we emphasize that correlation is not causation, and high Lift—such as `27.18` on Scandinavian Christmas ornaments—does not automatically mean highest sales volume."

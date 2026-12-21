"""Data cleaning, auditing, and star-schema preparation pipeline for UCI Online Retail."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from python import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def _has_word(text: str, words: Tuple[str, ...]) -> bool:
    """Return True if any keyword appears as a whole word/phrase in text."""
    pattern = r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b"
    return bool(re.search(pattern, text))


def assign_product_category(description: str) -> str:
    """Assign a deterministic retail category from product description keywords."""
    desc = str(description).upper()
    if _has_word(desc, ("CHRISTMAS", "XMAS", "ADVENT", "EASTER", "HALLOWEEN", "PARTY", "BUNTING", "BALLOON", "GARLAND", "WRAP", "RIBBON")):
        return "Seasonal & Party"
    if _has_word(desc, ("BAG", "BAGS", "TOTE", "POUCH", "PURSE", "BACKPACK", "SHOPPER", "LUNCH BOX", "RUCKSACK")):
        return "Bags & Lunchware"
    if _has_word(desc, ("CANDLE", "CANDLES", "LANTERN", "T-LIGHT", "TEALIGHT", "LAMP", "LIGHT", "NIGHT LIGHT", "TORCH")):
        return "Lighting & Candles"
    if _has_word(desc, ("MUG", "CUP", "TEACUP", "SAUCER", "PLATE", "BOWL", "CAKE", "CAKESTAND", "TEAPOT", "KITCHEN", "SPOON", "FORK", "TRAY", "GLASS", "BOTTLE", "JAR", "TIN", "TINS")):
        return "Kitchenware & Dining"
    if _has_word(desc, ("HEART", "SIGN", "FRAME", "CLOCK", "MIRROR", "VASE", "CUSHION", "DOORMAT", "HOOK", "HOLDER", "PLAQUE", "HANGING", "DECORATION")):
        return "Home Decor"
    if _has_word(desc, ("NOTEBOOK", "PEN", "PENCIL", "CARD", "STICKER", "TAPE", "JOURNAL", "BOOK", "CALENDAR", "ENVELOPE")):
        return "Stationery & Gifts"
    if _has_word(desc, ("TOY", "GAME", "DOLL", "PUZZLE", "PLUSH", "MONEY BOX", "KIDS", "CHILDRENS")):
        return "Toys & Kids"
    return "General Merchandise"


def load_raw_dataset(raw_path: Path | None = None) -> pd.DataFrame:
    """Load the raw UCI Online Retail dataset from Excel or CSV."""
    if raw_path is None:
        if config.RAW_XLSX_PATH.exists():
            raw_path = config.RAW_XLSX_PATH
        elif config.RAW_CSV_PATH.exists():
            raw_path = config.RAW_CSV_PATH
        else:
            raise FileNotFoundError(
                f"Raw dataset not found in {config.DATA_RAW_DIR}. "
                "Please place 'Online Retail.xlsx' or 'Online Retail.csv' in data/raw/."
            )

    logger.info("Loading raw dataset from %s ...", raw_path)
    if raw_path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(
            raw_path,
            dtype={"InvoiceNo": str, "StockCode": str, "Description": str, "Country": str},
        )
    else:
        df = pd.read_csv(
            raw_path,
            dtype={"InvoiceNo": str, "StockCode": str, "Description": str, "Country": str},
            encoding="latin1",
        )
    logger.info("Loaded %d raw rows and %d columns.", len(df), df.shape[1])
    return df


def clean_transactions(
    df_raw: pd.DataFrame,
    min_product_baskets: int = config.MIN_PRODUCT_BASKETS,
    min_basket_size: int = config.MIN_BASKET_SIZE,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Clean raw retail transactions with full step-by-step auditability.

    Returns:
        cleaned_df: Unique (InvoiceNo, StockCode) cleaned transaction lines.
        eligible_df: Multi-item, non-rare transactions eligible for MBA mining.
        basket_df: Basket-level summary per InvoiceNo.
        quality_report_df: Detailed data-quality audit table.
    """
    config.DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    config.DATA_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    df = df_raw.copy()
    original_rows = len(df)
    audit_records: List[Dict[str, object]] = []

    def record_step(
        step_order: int,
        metric_name: str,
        category: str,
        rows_before: int,
        rows_removed: int,
        rows_after: int,
        reason: str,
    ) -> None:
        pct_removed = round((rows_removed / original_rows) * 100, 4) if original_rows else 0.0
        audit_records.append(
            {
                "step_order": step_order,
                "metric_name": metric_name,
                "category": category,
                "rows_before": int(rows_before),
                "rows_removed_or_flagged": int(rows_removed),
                "rows_after": int(rows_after),
                "pct_of_original": pct_removed,
                "reason": reason,
            }
        )

    # Pre-cleaning raw anomaly snapshot (non-exclusive diagnostic counts)
    raw_missing_invoice = int(df["InvoiceNo"].isna().sum())
    raw_missing_stock = int(df["StockCode"].isna().sum())
    raw_missing_desc = int(df["Description"].isna().sum())
    raw_missing_cust = int(df["CustomerID"].isna().sum())
    raw_cancelled = int(df["InvoiceNo"].astype(str).str.strip().str.upper().str.startswith("C").sum())
    raw_neg_qty = int((df["Quantity"] <= 0).sum())
    raw_invalid_price = int((df["UnitPrice"] <= 0).sum())
    raw_exact_dups = int(df.duplicated().sum())

    record_step(0, "Original Raw Dataset", "Baseline", original_rows, 0, original_rows, "Raw rows loaded from UCI Online Retail dataset")

    # Step 1: Missing InvoiceNo
    before = len(df)
    df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()
    df.loc[df["InvoiceNo"].isin(["", "nan", "None", "NAN"]), "InvoiceNo"] = np.nan
    df = df.dropna(subset=["InvoiceNo"])
    record_step(1, "Missing InvoiceNo Removed", "Cleaning Filter", before, before - len(df), len(df), f"Removed records with null/blank InvoiceNo (raw nulls: {raw_missing_invoice})")

    # Step 2: Missing StockCode
    before = len(df)
    df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()
    df.loc[df["StockCode"].isin(["", "NAN", "NONE"]), "StockCode"] = np.nan
    df = df.dropna(subset=["StockCode"])
    record_step(2, "Missing StockCode Removed", "Cleaning Filter", before, before - len(df), len(df), f"Removed records with null/blank StockCode (raw nulls: {raw_missing_stock})")

    # Step 3: Missing Description
    before = len(df)
    df["Description"] = df["Description"].astype(str).str.strip()
    df.loc[df["Description"].str.lower().isin(["", "nan", "none"]), "Description"] = np.nan
    df = df.dropna(subset=["Description"])
    record_step(3, "Missing Description Removed", "Cleaning Filter", before, before - len(df), len(df), f"Removed records with null/blank Description (raw nulls: {raw_missing_desc})")

    # Step 4: Missing CustomerID
    before = len(df)
    df = df.dropna(subset=["CustomerID"])
    df["CustomerID"] = df["CustomerID"].astype(np.int64)
    record_step(4, "Missing CustomerID Removed", "Cleaning Filter", before, before - len(df), len(df), f"Removed guest/unidentified rows missing CustomerID (raw nulls: {raw_missing_cust})")

    # Step 5: Cancelled Transactions (InvoiceNo starting with 'C')
    before = len(df)
    is_cancelled = df["InvoiceNo"].str.upper().str.startswith("C")
    df = df[~is_cancelled]
    record_step(5, "Cancelled Transactions Removed", "Cleaning Filter", before, before - len(df), len(df), f"Removed credit notes / cancelled invoices starting with 'C' (raw cancelled: {raw_cancelled})")

    # Step 6: Negative or Zero Quantity
    before = len(df)
    df = df[df["Quantity"] > 0]
    record_step(6, "Invalid/Negative Quantity Removed", "Cleaning Filter", before, before - len(df), len(df), f"Removed rows with Quantity <= 0 (raw Quantity <= 0: {raw_neg_qty})")

    # Step 7: Zero or Negative UnitPrice
    before = len(df)
    df = df[df["UnitPrice"] > 0]
    record_step(7, "Invalid/Zero UnitPrice Removed", "Cleaning Filter", before, before - len(df), len(df), f"Removed rows with UnitPrice <= 0 (raw UnitPrice <= 0: {raw_invalid_price})")

    # Step 8: Invalid or Non-Product StockCodes & Adjustment Descriptions
    before = len(df)
    is_non_prod_code = (
        df["StockCode"].isin(config.NON_PRODUCT_STOCK_CODES)
        | df["StockCode"].str.startswith(config.NON_PRODUCT_STOCK_PREFIXES)
    )
    desc_lower = df["Description"].str.lower().str.strip()
    is_invalid_desc = desc_lower.isin(config.INVALID_DESCRIPTION_MARKERS) | (desc_lower.str.len() < 3)
    df = df[~(is_non_prod_code | is_invalid_desc)]
    record_step(8, "Invalid/Non-Product Records Removed", "Cleaning Filter", before, before - len(df), len(df), "Removed postage, bank charges, manual adjustments, samples, and gift vouchers")

    # Step 9: Exact Duplicate Transaction Lines
    before = len(df)
    df = df.drop_duplicates()
    record_step(9, "Exact Duplicate Lines Removed", "Deduplication", before, before - len(df), len(df), f"Dropped exact duplicate rows across all columns (raw exact duplicates: {raw_exact_dups})")

    # Parse timestamps and compute LineTotal
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["Country"] = df["Country"].fillna("Unknown").astype(str).str.strip()
    df["Description"] = df["Description"].str.replace(r"\s+", " ", regex=True).str.strip()
    df["LineTotal"] = df["Quantity"] * df["UnitPrice"]

    # Step 10: Canonicalize Description 1-to-1 per StockCode (mode description)
    canonical_desc = (
        df.groupby(["StockCode", "Description"])
        .size()
        .reset_index(name="freq")
        .sort_values(["StockCode", "freq", "Description"], ascending=[True, False, True])
        .drop_duplicates(subset=["StockCode"])
        .set_index("StockCode")["Description"]
    )
    df["Description"] = df["StockCode"].map(canonical_desc)

    # Step 11: Consolidate Same-(InvoiceNo, StockCode) Lines so one basket never double-counts a SKU
    before = len(df)
    cleaned_df = (
        df.groupby(["InvoiceNo", "StockCode"], as_index=False)
        .agg(
            Description=("Description", "first"),
            CustomerID=("CustomerID", "first"),
            Country=("Country", "first"),
            InvoiceDate=("InvoiceDate", "min"),
            Quantity=("Quantity", "sum"),
            LineTotal=("LineTotal", "sum"),
        )
    )
    cleaned_df["UnitPrice"] = (cleaned_df["LineTotal"] / cleaned_df["Quantity"]).round(2)
    cleaned_df["LineTotal"] = cleaned_df["LineTotal"].round(2)
    cleaned_df["ProductCategory"] = cleaned_df["Description"].map(assign_product_category)
    cleaned_df["DateKey"] = cleaned_df["InvoiceDate"].dt.strftime("%Y%m%d").astype(int)
    record_step(
        10,
        "Same-Invoice Duplicate SKUs Consolidated",
        "Deduplication",
        before,
        before - len(cleaned_df),
        len(cleaned_df),
        "Aggregated multiple line items sharing the same (InvoiceNo, StockCode) to enforce 1 row per item per basket",
    )

    # Step 12: Rare Product Identification
    product_basket_counts = cleaned_df.groupby("StockCode")["InvoiceNo"].nunique()
    rare_codes = set(product_basket_counts[product_basket_counts < min_product_baskets].index)
    cleaned_df["IsRareProduct"] = cleaned_df["StockCode"].isin(rare_codes).astype(int)

    rare_product_count = len(rare_codes)
    rare_line_count = int(cleaned_df["IsRareProduct"].sum())

    # Step 13: Basket Size & Eligibility Calculation (Single-Item Basket Handling)
    total_basket_sizes = cleaned_df.groupby("InvoiceNo")["StockCode"].nunique().rename("BasketSize")
    non_rare_df = cleaned_df[cleaned_df["IsRareProduct"] == 0]
    eligible_item_counts = non_rare_df.groupby("InvoiceNo")["StockCode"].nunique().rename("EligibleItemCount")

    cleaned_df = cleaned_df.merge(total_basket_sizes, on="InvoiceNo", how="left")
    cleaned_df = cleaned_df.merge(eligible_item_counts, on="InvoiceNo", how="left")
    cleaned_df["EligibleItemCount"] = cleaned_df["EligibleItemCount"].fillna(0).astype(int)
    cleaned_df["IsEligibleBasket"] = (cleaned_df["EligibleItemCount"] >= min_basket_size).astype(int)

    # Build Basket-Level Dataset
    basket_df = (
        cleaned_df.groupby("InvoiceNo", as_index=False)
        .agg(
            CustomerID=("CustomerID", "first"),
            Country=("Country", "first"),
            InvoiceDate=("InvoiceDate", "min"),
            DateKey=("DateKey", "first"),
            BasketSize=("BasketSize", "first"),
            EligibleItemCount=("EligibleItemCount", "first"),
            TotalQuantity=("Quantity", "sum"),
            BasketRevenue=("LineTotal", "sum"),
            IsEligibleBasket=("IsEligibleBasket", "first"),
        )
    )
    basket_df["BasketRevenue"] = basket_df["BasketRevenue"].round(2)
    basket_df["IsSingleItemBasket"] = (basket_df["BasketSize"] == 1).astype(int)

    # Eligible Transactions for MBA Mining (multi-item baskets, non-rare products)
    eligible_df = cleaned_df[
        (cleaned_df["IsEligibleBasket"] == 1) & (cleaned_df["IsRareProduct"] == 0)
    ].copy()

    total_cleaned_invoices = int(basket_df["InvoiceNo"].nunique())
    single_item_baskets = int((basket_df["BasketSize"] == 1).sum())
    eligible_basket_count = int(eligible_df["InvoiceNo"].nunique())
    non_eligible_baskets = total_cleaned_invoices - eligible_basket_count

    # Append summary and MBA scope audit rows
    record_step(11, "Cleaned Transaction Lines (Final Cleaned Dataset)", "Summary", len(cleaned_df), 0, len(cleaned_df), "Unique (InvoiceNo, StockCode) lines retained across all valid invoices")
    record_step(12, "Total Cleaned Invoices", "Summary", total_cleaned_invoices, 0, total_cleaned_invoices, "Total distinct valid invoices after cleaning")
    record_step(13, "Single-Item Baskets (BasketSize = 1)", "MBA Filter", total_cleaned_invoices, single_item_baskets, total_cleaned_invoices - single_item_baskets, "Single-item invoices retained in FACT_TRANSACTION (IS_ELIGIBLE_BASKET=0) but excluded from association mining")
    record_step(14, f"Rare Products (< {min_product_baskets} Baskets)", "MBA Filter", int(cleaned_df["StockCode"].nunique()), rare_product_count, int(cleaned_df["StockCode"].nunique()) - rare_product_count, f"Rare SKUs flagged IS_RARE_PRODUCT=1 ({rare_line_count} transaction lines excluded from MBA)")
    record_step(15, "Eligible Multi-Item Baskets (N)", "MBA Universe", total_cleaned_invoices, non_eligible_baskets, eligible_basket_count, f"Distinct invoices with >= {min_basket_size} non-rare products used as denominator N in Support/Confidence/Lift")
    record_step(16, "Eligible Transaction Lines for MBA", "MBA Universe", len(cleaned_df), len(cleaned_df) - len(eligible_df), len(eligible_df), "Lines belonging to eligible multi-item baskets and non-rare SKUs")

    # Add raw anomaly reference rows at the end for complete audit visibility
    raw_audit_rows = [
        (90, "Raw Missing InvoiceNo (Pre-Filter)", "Raw Audit", original_rows, raw_missing_invoice, original_rows - raw_missing_invoice, "Raw rows with missing InvoiceNo"),
        (91, "Raw Missing StockCode (Pre-Filter)", "Raw Audit", original_rows, raw_missing_stock, original_rows - raw_missing_stock, "Raw rows with missing StockCode"),
        (92, "Raw Missing Description (Pre-Filter)", "Raw Audit", original_rows, raw_missing_desc, original_rows - raw_missing_desc, "Raw rows with missing Description"),
        (93, "Raw Missing CustomerID (Pre-Filter)", "Raw Audit", original_rows, raw_missing_cust, original_rows - raw_missing_cust, "Raw rows with missing CustomerID"),
        (94, "Raw Cancelled Transactions (Pre-Filter)", "Raw Audit", original_rows, raw_cancelled, original_rows - raw_cancelled, "Raw rows where InvoiceNo starts with 'C'"),
        (95, "Raw Quantity <= 0 (Pre-Filter)", "Raw Audit", original_rows, raw_neg_qty, original_rows - raw_neg_qty, "Raw rows with zero or negative Quantity"),
        (96, "Raw UnitPrice <= 0 (Pre-Filter)", "Raw Audit", original_rows, raw_invalid_price, original_rows - raw_invalid_price, "Raw rows with zero or negative UnitPrice"),
        (97, "Raw Exact Duplicates (Pre-Filter)", "Raw Audit", original_rows, raw_exact_dups, original_rows - raw_exact_dups, "Raw rows identical across all 8 original columns"),
    ]
    for step_order, metric_name, category, rb, rr, ra, reason in raw_audit_rows:
        record_step(step_order, metric_name, category, rb, rr, ra, reason)

    quality_report_df = pd.DataFrame(audit_records)

    # Save processed datasets and data quality report
    cleaned_df.to_csv(config.CLEANED_TRANSACTIONS_PATH, index=False)
    eligible_df.to_csv(config.ELIGIBLE_TRANSACTIONS_PATH, index=False)
    basket_df.to_csv(config.BASKET_LEVEL_PATH, index=False)
    quality_report_df.to_csv(config.DATA_QUALITY_REPORT_PATH, index=False)

    # Export Star Schema CSVs for Oracle SQL & Power BI
    export_star_schema_csvs(cleaned_df)

    logger.info(
        "Cleaning complete: %d raw -> %d cleaned lines | %d cleaned invoices | %d eligible baskets.",
        original_rows,
        len(cleaned_df),
        total_cleaned_invoices,
        eligible_basket_count,
    )
    return cleaned_df, eligible_df, basket_df, quality_report_df


def export_star_schema_csvs(cleaned_df: pd.DataFrame) -> None:
    """Export normalized DIM_PRODUCT, DIM_CUSTOMER, DIM_DATE, and FACT_TRANSACTION CSVs."""
    # 1. DIM_PRODUCT
    dim_product = (
        cleaned_df.groupby("StockCode", as_index=False)
        .agg(
            DESCRIPTION=("Description", "first"),
            PRODUCT_CATEGORY=("ProductCategory", "first"),
            AVG_UNIT_PRICE=("UnitPrice", "mean"),
            IS_RARE_PRODUCT=("IsRareProduct", "max"),
            TOTAL_BASKETS=("InvoiceNo", "nunique"),
        )
        .rename(columns={"StockCode": "STOCK_CODE"})
    )
    dim_product["AVG_UNIT_PRICE"] = dim_product["AVG_UNIT_PRICE"].round(2)
    dim_product.to_csv(config.DIM_PRODUCT_PATH, index=False)

    # 2. DIM_CUSTOMER
    cust_country = (
        cleaned_df.groupby(["CustomerID", "Country"])
        .size()
        .reset_index(name="cnt")
        .sort_values(["CustomerID", "cnt", "Country"], ascending=[True, False, True])
        .drop_duplicates(subset=["CustomerID"])
        .set_index("CustomerID")["Country"]
    )
    dim_customer = (
        cleaned_df.groupby("CustomerID", as_index=False)
        .agg(
            FIRST_PURCHASE_DATE=("InvoiceDate", "min"),
            LAST_PURCHASE_DATE=("InvoiceDate", "max"),
            TOTAL_INVOICES=("InvoiceNo", "nunique"),
            TOTAL_SPEND=("LineTotal", "sum"),
        )
        .rename(columns={"CustomerID": "CUSTOMER_ID"})
    )
    dim_customer["COUNTRY"] = dim_customer["CUSTOMER_ID"].map(cust_country)
    dim_customer["FIRST_PURCHASE_DATE"] = pd.to_datetime(dim_customer["FIRST_PURCHASE_DATE"]).dt.strftime("%Y-%m-%d")
    dim_customer["LAST_PURCHASE_DATE"] = pd.to_datetime(dim_customer["LAST_PURCHASE_DATE"]).dt.strftime("%Y-%m-%d")
    dim_customer["TOTAL_SPEND"] = dim_customer["TOTAL_SPEND"].round(2)
    dim_customer = dim_customer[
        ["CUSTOMER_ID", "COUNTRY", "FIRST_PURCHASE_DATE", "LAST_PURCHASE_DATE", "TOTAL_INVOICES", "TOTAL_SPEND"]
    ]
    dim_customer.to_csv(config.DIM_CUSTOMER_PATH, index=False)

    # 3. DIM_DATE
    unique_dates = pd.DataFrame({"FULL_DATE": pd.to_datetime(cleaned_df["InvoiceDate"].dt.date).drop_duplicates().sort_values()})
    dim_date = pd.DataFrame(
        {
            "DATE_KEY": unique_dates["FULL_DATE"].dt.strftime("%Y%m%d").astype(int),
            "FULL_DATE": unique_dates["FULL_DATE"].dt.strftime("%Y-%m-%d"),
            "YEAR_NUM": unique_dates["FULL_DATE"].dt.year,
            "QUARTER_NUM": unique_dates["FULL_DATE"].dt.quarter,
            "MONTH_NUM": unique_dates["FULL_DATE"].dt.month,
            "MONTH_NAME": unique_dates["FULL_DATE"].dt.strftime("%B"),
            "YEAR_MONTH": unique_dates["FULL_DATE"].dt.strftime("%Y-%m"),
            "DAY_OF_MONTH": unique_dates["FULL_DATE"].dt.day,
            "DAY_OF_WEEK": unique_dates["FULL_DATE"].dt.dayofweek + 1,
            "DAY_NAME": unique_dates["FULL_DATE"].dt.strftime("%A"),
            "IS_WEEKEND": (unique_dates["FULL_DATE"].dt.dayofweek >= 5).astype(int),
        }
    )
    dim_date.to_csv(config.DIM_DATE_PATH, index=False)

    # 4. FACT_TRANSACTION
    fact_tx = pd.DataFrame(
        {
            "TRANSACTION_SK": np.arange(1, len(cleaned_df) + 1),
            "INVOICE_NO": cleaned_df["InvoiceNo"],
            "STOCK_CODE": cleaned_df["StockCode"],
            "CUSTOMER_ID": cleaned_df["CustomerID"],
            "DATE_KEY": cleaned_df["DateKey"],
            "INVOICE_TIMESTAMP": cleaned_df["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "QUANTITY": cleaned_df["Quantity"],
            "UNIT_PRICE": cleaned_df["UnitPrice"],
            "LINE_TOTAL": cleaned_df["LineTotal"],
            "BASKET_SIZE": cleaned_df["BasketSize"],
            "IS_ELIGIBLE_BASKET": cleaned_df["IsEligibleBasket"],
        }
    )
    fact_tx.to_csv(config.FACT_TRANSACTION_PATH, index=False)
    logger.info("Exported star schema CSVs to %s", config.DATA_OUTPUT_DIR)


def main() -> None:
    """Run full cleaning and star-schema export pipeline."""
    df_raw = load_raw_dataset()
    clean_transactions(df_raw)


if __name__ == "__main__":
    main()

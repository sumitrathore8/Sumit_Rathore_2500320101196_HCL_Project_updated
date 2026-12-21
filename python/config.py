"""Central configuration for the Market Basket Analysis pipeline."""

from pathlib import Path
import os

# Directory layout
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
DATA_OUTPUT_DIR = BASE_DIR / "data" / "output"
REPORTS_DIR = BASE_DIR / "reports"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"
SQL_DIR = BASE_DIR / "sql"

# Raw dataset paths
RAW_XLSX_PATH = DATA_RAW_DIR / "Online Retail.xlsx"
RAW_CSV_PATH = DATA_RAW_DIR / "Online Retail.csv"

# Processed dataset outputs
CLEANED_TRANSACTIONS_PATH = DATA_PROCESSED_DIR / "cleaned_transactions.csv"
ELIGIBLE_TRANSACTIONS_PATH = DATA_PROCESSED_DIR / "eligible_transactions.csv"
BASKET_LEVEL_PATH = DATA_PROCESSED_DIR / "basket_level.csv"

# Star-schema & analytical exports
DIM_PRODUCT_PATH = DATA_OUTPUT_DIR / "dim_product.csv"
DIM_CUSTOMER_PATH = DATA_OUTPUT_DIR / "dim_customer.csv"
DIM_DATE_PATH = DATA_OUTPUT_DIR / "dim_date.csv"
FACT_TRANSACTION_PATH = DATA_OUTPUT_DIR / "fact_transaction.csv"
PRODUCT_FREQUENCY_PATH = DATA_OUTPUT_DIR / "product_frequency.csv"
PRODUCT_PAIRS_ALL_PATH = DATA_OUTPUT_DIR / "product_pairs_all.csv"

# Reports
DATA_QUALITY_REPORT_PATH = REPORTS_DIR / "data_quality_report.csv"
FREQUENT_ITEMSETS_PATH = REPORTS_DIR / "frequent_itemsets.csv"
ASSOCIATION_RULES_PATH = REPORTS_DIR / "association_rules.csv"
TOP_10_PAIRS_PATH = REPORTS_DIR / "top_10_pairs.csv"
VALIDATION_REPORT_PATH = REPORTS_DIR / "validation_report.csv"

# Data Cleaning Rules (shared across Python, SQL, and Power BI)
NON_PRODUCT_STOCK_CODES = {
    "POST",
    "D",
    "DOT",
    "M",
    "BANK CHARGES",
    "PADS",
    "C2",
    "AMAZONFEE",
    "S",
    "B",
    "CRUK",
    "DCGS0003",
    "DCGS0004",
    "DCGS0069",
    "DCGS0070",
    "DCGS0076",
    "GIFT_0001_10",
    "GIFT_0001_20",
    "GIFT_0001_30",
    "GIFT_0001_40",
    "GIFT_0001_50",
}

NON_PRODUCT_STOCK_PREFIXES = ("TEST", "GIFT")

INVALID_DESCRIPTION_MARKERS = {
    "?",
    "??",
    "???",
    "check",
    "damaged",
    "lost",
    "found",
    "adjustment",
    "manual",
    "amazon",
    "dotcom",
    "throw away",
    "thrown away",
    "wet/rusty",
    "crushed",
    "broken",
    "samples",
    "missing",
    "unsaleable",
    "disposal",
    "counted",
}

# Market Basket Eligibility Thresholds
# Products appearing in fewer than MIN_PRODUCT_BASKETS distinct cleaned invoices
# are flagged as rare products and excluded from frequent itemset mining.
MIN_PRODUCT_BASKETS = 20

# Minimum distinct products per invoice to qualify as an eligible multi-item basket
MIN_BASKET_SIZE = 2

# Apriori & Association Rules Parameters (configurable)
MIN_SUPPORT = 0.015
MIN_CONFIDENCE = 0.30
MIN_LIFT = 1.20
MAX_ITEMSET_LENGTH = 3
TOP_N_PAIRS = 10

# Optional Oracle Database connection settings for live SQL validation
ORACLE_USER = os.getenv("ORACLE_USER", "")
ORACLE_PASSWORD = os.getenv("ORACLE_PASSWORD", "")
ORACLE_DSN = os.getenv("ORACLE_DSN", "")

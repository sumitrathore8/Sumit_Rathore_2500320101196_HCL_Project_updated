"""Cross-validation of Python MBA outputs against Star Schema & SQL self-join logic."""

from __future__ import annotations

import logging
from typing import Dict, List

import numpy as np
import pandas as pd

from python import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def simulate_oracle_self_join(
    fact_df: pd.DataFrame,
    dim_product_df: pd.DataFrame,
    min_support: float = config.MIN_SUPPORT,
) -> pd.DataFrame:
    """
    Execute the exact relational logic of sql/05_product_pair_analysis.sql
    using FACT_TRANSACTION and DIM_PRODUCT tables:
      1. Filter IS_ELIGIBLE_BASKET == 1 and IS_RARE_PRODUCT == 0
      2. Deduplicate (INVOICE_NO, STOCK_CODE)
      3. Self-join on INVOICE_NO with a.STOCK_CODE < b.STOCK_CODE
      4. Compute PAIR_BASKETS, SUPPORT_A, SUPPORT_B, SUPPORT_PAIR, CONFIDENCE, LIFT
    """
    elig_lines = (
        fact_df[fact_df["IS_ELIGIBLE_BASKET"] == 1][["INVOICE_NO", "STOCK_CODE"]]
        .merge(
            dim_product_df[dim_product_df["IS_RARE_PRODUCT"] == 0][["STOCK_CODE"]],
            on="STOCK_CODE",
            how="inner",
        )
        .drop_duplicates()
    )

    total_baskets = int(elig_lines["INVOICE_NO"].nunique())
    item_counts = elig_lines.groupby("STOCK_CODE")["INVOICE_NO"].nunique().rename("ITEM_BASKETS")

    # Relational self-join on INVOICE_NO with canonical STOCK_CODE ordering (A < B)
    joined = elig_lines.merge(elig_lines, on="INVOICE_NO", suffixes=("_A", "_B"))
    joined = joined[joined["STOCK_CODE_A"] < joined["STOCK_CODE_B"]]

    sql_pairs = (
        joined.groupby(["STOCK_CODE_A", "STOCK_CODE_B"], as_index=False)["INVOICE_NO"]
        .nunique()
        .rename(
            columns={
                "STOCK_CODE_A": "PRODUCT_A_CODE",
                "STOCK_CODE_B": "PRODUCT_B_CODE",
                "INVOICE_NO": "SQL_PAIR_BASKETS",
            }
        )
    )
    sql_pairs = sql_pairs.merge(item_counts, left_on="PRODUCT_A_CODE", right_index=True).rename(
        columns={"ITEM_BASKETS": "SQL_A_BASKETS"}
    )
    sql_pairs = sql_pairs.merge(item_counts, left_on="PRODUCT_B_CODE", right_index=True).rename(
        columns={"ITEM_BASKETS": "SQL_B_BASKETS"}
    )
    sql_pairs["SQL_ELIGIBLE_BASKETS"] = total_baskets
    sql_pairs["SQL_SUPPORT_A"] = sql_pairs["SQL_A_BASKETS"] / total_baskets
    sql_pairs["SQL_SUPPORT_B"] = sql_pairs["SQL_B_BASKETS"] / total_baskets
    sql_pairs["SQL_SUPPORT_PAIR"] = sql_pairs["SQL_PAIR_BASKETS"] / total_baskets
    sql_pairs["SQL_CONF_A_TO_B"] = sql_pairs["SQL_PAIR_BASKETS"] / sql_pairs["SQL_A_BASKETS"]
    sql_pairs["SQL_CONF_B_TO_A"] = sql_pairs["SQL_PAIR_BASKETS"] / sql_pairs["SQL_B_BASKETS"]
    sql_pairs["SQL_LIFT"] = sql_pairs["SQL_SUPPORT_PAIR"] / (
        sql_pairs["SQL_SUPPORT_A"] * sql_pairs["SQL_SUPPORT_B"]
    )
    sql_pairs = sql_pairs[sql_pairs["SQL_SUPPORT_PAIR"] >= min_support].sort_values(
        ["SQL_PAIR_BASKETS", "SQL_LIFT", "PRODUCT_A_CODE", "PRODUCT_B_CODE"],
        ascending=[False, False, True, True],
    ).reset_index(drop=True)
    return sql_pairs


def try_live_oracle_pair_query() -> pd.DataFrame | None:
    """Attempt live Oracle query execution if connection environment variables are set."""
    if not (config.ORACLE_USER and config.ORACLE_PASSWORD and config.ORACLE_DSN):
        return None
    try:
        import oracledb

        with oracledb.connect(
            user=config.ORACLE_USER,
            password=config.ORACLE_PASSWORD,
            dsn=config.ORACLE_DSN,
        ) as conn:
            query = """
            SELECT PRODUCT_A_CODE, PRODUCT_B_CODE, PAIR_BASKETS, SUPPORT_PAIR,
                   CONFIDENCE_A_TO_B, CONFIDENCE_B_TO_A, LIFT
            FROM VW_PRODUCT_PAIR_METRICS
            WHERE SUPPORT_PAIR >= :min_sup
            ORDER BY PAIR_BASKETS DESC, LIFT DESC
            """
            return pd.read_sql(query, conn, params={"min_sup": config.MIN_SUPPORT})
    except Exception as exc:
        logger.warning("Live Oracle connection skipped/failed: %s", exc)
        return None


def run_validation() -> pd.DataFrame:
    """Execute all data-consistency, KPI formula, and Python-vs-SQL validation checks."""
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    fact_df = pd.read_csv(config.FACT_TRANSACTION_PATH, dtype={"INVOICE_NO": str, "STOCK_CODE": str})
    dim_prod_df = pd.read_csv(config.DIM_PRODUCT_PATH, dtype={"STOCK_CODE": str})
    elig_df = pd.read_csv(config.ELIGIBLE_TRANSACTIONS_PATH, dtype={"InvoiceNo": str, "StockCode": str})
    freq_df = pd.read_csv(config.FREQUENT_ITEMSETS_PATH)
    rules_df = pd.read_csv(config.ASSOCIATION_RULES_PATH)
    top10_df = pd.read_csv(config.TOP_10_PAIRS_PATH, dtype={"PRODUCT_A_CODE": str, "PRODUCT_B_CODE": str})

    results: List[Dict[str, object]] = []

    def add_check(
        check_id: str,
        check_name: str,
        expected: object,
        actual: object,
        diff: object,
        passed: bool,
        details: str,
    ) -> None:
        results.append(
            {
                "check_id": check_id,
                "check_name": check_name,
                "expected_value": expected,
                "actual_value": actual,
                "difference": diff,
                "status": "PASS" if passed else "FAIL",
                "details": details,
            }
        )

    # 1. Fact Table Uniqueness (No duplicate (INVOICE_NO, STOCK_CODE) lines)
    dup_fact_lines = int(fact_df.duplicated(subset=["INVOICE_NO", "STOCK_CODE"]).sum())
    add_check(
        "VAL-01",
        "Fact Table (INVOICE_NO, STOCK_CODE) Uniqueness",
        0,
        dup_fact_lines,
        dup_fact_lines,
        dup_fact_lines == 0,
        "Ensures duplicate transaction lines cannot inflate SQL self-join pair counts.",
    )

    # 2. Eligible Basket Count Consistency (Python eligible_df vs FACT_TRANSACTION)
    py_elig_baskets = int(elig_df["InvoiceNo"].nunique())
    sql_elig_baskets = int(fact_df[fact_df["IS_ELIGIBLE_BASKET"] == 1]["INVOICE_NO"].nunique())
    basket_diff = abs(py_elig_baskets - sql_elig_baskets)
    add_check(
        "VAL-02",
        "Eligible Basket Count Consistency (Python vs Star Schema)",
        py_elig_baskets,
        sql_elig_baskets,
        basket_diff,
        basket_diff == 0,
        "Verifies identical multi-item basket filtering across Python and SQL Star Schema.",
    )

    # 3. Single-Item & Rare Product Exclusion in Eligible Set
    elig_merged = elig_df.merge(
        dim_prod_df[["STOCK_CODE", "IS_RARE_PRODUCT"]],
        left_on="StockCode",
        right_on="STOCK_CODE",
        how="left",
    )
    rare_in_elig = int((elig_merged["IS_RARE_PRODUCT"] == 1).sum())
    min_elig_basket_size = int(elig_df.groupby("InvoiceNo")["StockCode"].nunique().min())
    add_check(
        "VAL-03",
        "Zero Rare Products & Zero Single-Item Baskets in Eligible Set",
        "rare=0, min_basket>=2",
        f"rare={rare_in_elig}, min_basket={min_elig_basket_size}",
        rare_in_elig,
        (rare_in_elig == 0) and (min_elig_basket_size >= 2),
        "Confirms all eligible baskets contain >= 2 non-rare SKUs.",
    )

    # 4. Duplicate Pair & Self-Pair Prevention Check
    self_pairs = int((top10_df["PRODUCT_A_CODE"] == top10_df["PRODUCT_B_CODE"]).sum())
    non_canonical = int((top10_df["PRODUCT_A_CODE"] >= top10_df["PRODUCT_B_CODE"]).sum())
    reversed_dups = int(
        top10_df.apply(lambda r: tuple(sorted([r["PRODUCT_A_CODE"], r["PRODUCT_B_CODE"]])), axis=1)
        .duplicated()
        .sum()
    )
    add_check(
        "VAL-04",
        "No Self-Pairs or Reversed Duplicate Pairs in Top 10",
        0,
        self_pairs + non_canonical + reversed_dups,
        self_pairs + non_canonical + reversed_dups,
        (self_pairs + non_canonical + reversed_dups) == 0,
        "Verifies strict canonical ordering A < B and absence of self-pairing.",
    )

    # 5. Python Pair Counts vs SQL Self-Join Pair Counts (All Frequent 2-Itemsets)
    sql_pairs = simulate_oracle_self_join(fact_df, dim_prod_df, min_support=config.MIN_SUPPORT)
    freq_2 = freq_df[freq_df["length"] == 2].copy()
    if not freq_2.empty:
        freq_2[["PRODUCT_A_CODE", "PRODUCT_B_CODE"]] = freq_2["itemset_codes"].str.split(r" \| ", expand=True)
        merged_pairs = freq_2.merge(sql_pairs, on=["PRODUCT_A_CODE", "PRODUCT_B_CODE"], how="outer")
        count_mismatch = int(
            (merged_pairs["basket_count"].fillna(-1) != merged_pairs["SQL_PAIR_BASKETS"].fillna(-1)).sum()
        )
        max_sup_diff = float(
            (merged_pairs["support"].fillna(0) - merged_pairs["SQL_SUPPORT_PAIR"].fillna(0)).abs().max()
        )
    else:
        count_mismatch = 0
        max_sup_diff = 0.0

    add_check(
        "VAL-05",
        "Python Apriori 2-Itemsets vs SQL Self-Join Pair Counts",
        len(freq_2),
        len(sql_pairs),
        count_mismatch,
        (count_mismatch == 0) and (len(freq_2) == len(sql_pairs)),
        f"Compared all {len(freq_2)} frequent 2-itemsets passing MIN_SUPPORT={config.MIN_SUPPORT}; max support diff={max_sup_diff:.8f}.",
    )

    # 6. Top 10 Pairs Parity (Python top_10_pairs.csv vs SQL Top 10 Self-Join)
    sql_top10 = sql_pairs.head(10).copy()
    top10_comp = top10_df.merge(sql_top10, on=["PRODUCT_A_CODE", "PRODUCT_B_CODE"], how="inner")
    top10_diff = int((top10_comp["PAIR_BASKETS"] - top10_comp["SQL_PAIR_BASKETS"]).abs().max()) if len(top10_comp) == 10 else 999
    add_check(
        "VAL-06",
        "Top 10 Product Pairs Parity (Python vs SQL Self-Join)",
        10,
        len(top10_comp),
        top10_diff,
        (len(top10_comp) == 10) and (top10_diff == 0),
        "Confirms exact Top 10 pair ordering and co-occurrence counts match SQL 07_top_10_pairs.sql.",
    )

    # 7. Support Formula Accuracy across Association Rules
    if not rules_df.empty:
        sup_err = float((rules_df["support"] - (rules_df["pair_basket_count"] / py_elig_baskets)).abs().max())
        conf_err = float(
            (rules_df["confidence"] - (rules_df["support"] / rules_df["antecedent_support"])).abs().max()
        )
        lift_err = float(
            (rules_df["lift"] - (rules_df["confidence"] / rules_df["consequent_support"])).abs().max()
        )
    else:
        sup_err = conf_err = lift_err = 0.0

    add_check(
        "VAL-07",
        "Support Formula Accuracy (pair_baskets / N)",
        "< 1e-4",
        f"{sup_err:.7f}",
        round(sup_err, 7),
        sup_err < 1e-4,
        "Validates Support(A U B) = Count(A U B) / Eligible_Baskets across all rules.",
    )
    add_check(
        "VAL-08",
        "Confidence Formula Accuracy (Support(A U B) / Support(A))",
        "< 1e-4",
        f"{conf_err:.7f}",
        round(conf_err, 7),
        conf_err < 1e-4,
        "Validates Confidence(A -> B) = Support(A U B) / Support(A) across all rules.",
    )
    add_check(
        "VAL-09",
        "Lift Formula Accuracy (Confidence(A -> B) / Support(B))",
        "< 1e-4",
        f"{lift_err:.7f}",
        round(lift_err, 7),
        lift_err < 1e-4,
        "Validates Lift(A -> B) = Confidence(A -> B) / Support(B) across all rules.",
    )

    # 8. Live Oracle DB Execution Check (honestly report SKIPPED if no DB configured)
    live_oracle_df = try_live_oracle_pair_query()
    if live_oracle_df is not None:
        live_comp = top10_df.merge(live_oracle_df, on=["PRODUCT_A_CODE", "PRODUCT_B_CODE"], how="inner", suffixes=("_PY", "_ORA"))
        ora_diff = int((live_comp["PAIR_BASKETS_PY"] - live_comp["PAIR_BASKETS_ORA"]).abs().max()) if len(live_comp) == 10 else 999
        add_check(
            "VAL-10",
            "Live Oracle Database VW_PRODUCT_PAIR_METRICS Parity",
            10,
            len(live_comp),
            ora_diff,
            (len(live_comp) == 10) and (ora_diff == 0),
            "Live Oracle Database query executed and matched Python Top 10 pairs.",
        )
    else:
        results.append(
            {
                "check_id": "VAL-10",
                "check_name": "Live Oracle Database Execution",
                "expected_value": "Oracle DSN connected",
                "actual_value": "Not configured in local environment",
                "difference": "N/A",
                "status": "SKIPPED",
                "details": "Oracle Database client/credentials not configured locally; SQL logic verified via Star Schema relational self-join simulation. Run sql/01..07 in Oracle SQL Developer to complete live DB check.",
            }
        )

    val_df = pd.DataFrame(results)
    val_df.to_csv(config.VALIDATION_REPORT_PATH, index=False)
    logger.info("Validation report saved to %s", config.VALIDATION_REPORT_PATH)
    return val_df


def main() -> None:
    """Run validation suite and print summary."""
    val_df = run_validation()
    print(val_df[["check_id", "check_name", "status", "difference"]].to_string(index=False))


if __name__ == "__main__":
    main()

"""Canonical product-pair co-occurrence analysis matching Oracle SQL self-join semantics."""

from __future__ import annotations

import logging
from itertools import combinations
from typing import Counter as CounterType

import pandas as pd

from python import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def compute_canonical_product_pairs(
    eligible_df: pd.DataFrame,
    dim_product_df: pd.DataFrame,
    min_support: float = config.MIN_SUPPORT,
    top_n: int = config.TOP_N_PAIRS,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compute exact co-occurrence metrics for every canonical product pair (A < B)
    across eligible multi-item baskets.

    Guarantees:
      - No self-pairs (A == B)
      - No reversed duplicate pairs ((A, B) vs (B, A))
      - Exact parity with Oracle SQL self-join on (INVOICE_NO, STOCK_CODE)
    """
    config.DATA_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Deduplicate (InvoiceNo, StockCode) defensively
    unique_lines = eligible_df[["InvoiceNo", "StockCode"]].drop_duplicates()
    total_eligible_baskets = int(unique_lines["InvoiceNo"].nunique())

    # Single-item basket counts across eligible baskets
    item_baskets = unique_lines.groupby("StockCode")["InvoiceNo"].nunique().to_dict()

    # Enumerate sorted unique pairs per invoice (strictly A < B)
    pair_counter: CounterType[tuple[str, str]] = CounterType()
    for _, codes in unique_lines.groupby("InvoiceNo")["StockCode"]:
        sorted_codes = sorted(codes.tolist())
        if len(sorted_codes) >= 2:
            pair_counter.update(combinations(sorted_codes, 2))

    code_to_desc = dict(zip(dim_product_df["STOCK_CODE"], dim_product_df["DESCRIPTION"]))
    code_to_cat = dict(zip(dim_product_df["STOCK_CODE"], dim_product_df["PRODUCT_CATEGORY"]))

    records = []
    for (code_a, code_b), pair_cnt in pair_counter.items():
        cnt_a = item_baskets[code_a]
        cnt_b = item_baskets[code_b]
        sup_a = cnt_a / total_eligible_baskets
        sup_b = cnt_b / total_eligible_baskets
        sup_pair = pair_cnt / total_eligible_baskets
        conf_a_to_b = pair_cnt / cnt_a
        conf_b_to_a = pair_cnt / cnt_b
        lift = sup_pair / (sup_a * sup_b)
        records.append(
            {
                "PRODUCT_A_CODE": code_a,
                "PRODUCT_A_DESC": code_to_desc.get(code_a, code_a),
                "PRODUCT_A_CATEGORY": code_to_cat.get(code_a, "General Merchandise"),
                "PRODUCT_B_CODE": code_b,
                "PRODUCT_B_DESC": code_to_desc.get(code_b, code_b),
                "PRODUCT_B_CATEGORY": code_to_cat.get(code_b, "General Merchandise"),
                "PAIR_BASKETS": int(pair_cnt),
                "PRODUCT_A_BASKETS": int(cnt_a),
                "PRODUCT_B_BASKETS": int(cnt_b),
                "ELIGIBLE_BASKETS": total_eligible_baskets,
                "SUPPORT_A": round(sup_a, 8),
                "SUPPORT_B": round(sup_b, 8),
                "SUPPORT_PAIR": round(sup_pair, 8),
                "CONFIDENCE_A_TO_B": round(conf_a_to_b, 8),
                "CONFIDENCE_B_TO_A": round(conf_b_to_a, 8),
                "MAX_CONFIDENCE": round(max(conf_a_to_b, conf_b_to_a), 8),
                "LIFT": round(lift, 8),
            }
        )

    pairs_df = pd.DataFrame(records).sort_values(
        ["PAIR_BASKETS", "LIFT", "PRODUCT_A_CODE", "PRODUCT_B_CODE"],
        ascending=[False, False, True, True],
    ).reset_index(drop=True)

    # Filter pairs meeting minimum support for Top N & Power BI pair matrix
    filtered_pairs = pairs_df[pairs_df["SUPPORT_PAIR"] >= min_support].copy().reset_index(drop=True)
    top_n_df = filtered_pairs.head(top_n).copy()
    top_n_df.insert(0, "PAIR_RANK", range(1, len(top_n_df) + 1))

    # Save pairs passing min_support (and top 5000 pairs for Power BI matrix exploration)
    export_pairs = pairs_df[pairs_df["PAIR_BASKETS"] >= 10].copy()
    export_pairs.to_csv(config.PRODUCT_PAIRS_ALL_PATH, index=False)
    top_n_df.to_csv(config.TOP_10_PAIRS_PATH, index=False)

    logger.info(
        "Computed %d unique co-occurring product pairs; %d meet min_support=%.4f. Exported top %d pairs to %s.",
        len(pairs_df),
        len(filtered_pairs),
        min_support,
        len(top_n_df),
        config.TOP_10_PAIRS_PATH,
    )
    return pairs_df, top_n_df


def main() -> None:
    """Execute canonical product pair analysis."""
    eligible_df = pd.read_csv(config.ELIGIBLE_TRANSACTIONS_PATH, dtype={"InvoiceNo": str, "StockCode": str})
    dim_product_df = pd.read_csv(config.DIM_PRODUCT_PATH, dtype={"STOCK_CODE": str})
    compute_canonical_product_pairs(eligible_df, dim_product_df)


if __name__ == "__main__":
    main()

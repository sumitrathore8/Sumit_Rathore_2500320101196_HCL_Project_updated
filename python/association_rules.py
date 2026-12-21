"""Apriori frequent itemset mining, association rule generation, and visualizations."""

from __future__ import annotations

import logging
from typing import Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder

from python import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def build_basket_matrix(eligible_df: pd.DataFrame) -> pd.DataFrame:
    """Create a boolean (InvoiceNo x StockCode) basket incidence matrix."""
    baskets = (
        eligible_df.groupby("InvoiceNo")["StockCode"]
        .apply(lambda s: sorted(set(s.astype(str))))
        .tolist()
    )
    te = TransactionEncoder()
    te_ary = te.fit(baskets).transform(baskets, sparse=True)
    basket_matrix = pd.DataFrame.sparse.from_spmatrix(te_ary, columns=te.columns_)
    logger.info(
        "Built sparse basket matrix: %d eligible baskets x %d non-rare products.",
        basket_matrix.shape[0],
        basket_matrix.shape[1],
    )
    return basket_matrix


def compute_product_frequency(
    cleaned_df: pd.DataFrame,
    eligible_df: pd.DataFrame,
    dim_product_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute product-level purchase frequency, support, units sold, and revenue."""
    total_eligible_baskets = eligible_df["InvoiceNo"].nunique()

    cleaned_stats = (
        cleaned_df.groupby("StockCode", as_index=False)
        .agg(
            CLEANED_BASKETS=("InvoiceNo", "nunique"),
            TOTAL_UNITS_SOLD=("Quantity", "sum"),
            TOTAL_REVENUE=("LineTotal", "sum"),
        )
    )
    eligible_stats = (
        eligible_df.groupby("StockCode", as_index=False)
        .agg(ELIGIBLE_BASKETS=("InvoiceNo", "nunique"))
    )

    prod_freq = (
        dim_product_df[["STOCK_CODE", "DESCRIPTION", "PRODUCT_CATEGORY", "AVG_UNIT_PRICE", "IS_RARE_PRODUCT"]]
        .merge(cleaned_stats, left_on="STOCK_CODE", right_on="StockCode", how="left")
        .merge(eligible_stats, left_on="STOCK_CODE", right_on="StockCode", how="left")
        .drop(columns=["StockCode_x", "StockCode_y"], errors="ignore")
    )
    prod_freq["ELIGIBLE_BASKETS"] = prod_freq["ELIGIBLE_BASKETS"].fillna(0).astype(int)
    prod_freq["ELIGIBLE_SUPPORT"] = (
        prod_freq["ELIGIBLE_BASKETS"] / max(total_eligible_baskets, 1)
    ).round(6)
    prod_freq["TOTAL_REVENUE"] = prod_freq["TOTAL_REVENUE"].round(2)
    prod_freq = prod_freq.sort_values(["ELIGIBLE_BASKETS", "TOTAL_REVENUE"], ascending=[False, False]).reset_index(drop=True)
    prod_freq.to_csv(config.PRODUCT_FREQUENCY_PATH, index=False)
    logger.info("Saved product frequency table to %s", config.PRODUCT_FREQUENCY_PATH)
    return prod_freq


def run_apriori_mining(
    eligible_df: pd.DataFrame,
    dim_product_df: pd.DataFrame,
    min_support: float = config.MIN_SUPPORT,
    min_confidence: float = config.MIN_CONFIDENCE,
    min_lift: float = config.MIN_LIFT,
    max_len: int = config.MAX_ITEMSET_LENGTH,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Run Apriori and generate filtered association rules."""
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    config.SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    code_to_desc = dict(zip(dim_product_df["STOCK_CODE"], dim_product_df["DESCRIPTION"]))
    total_baskets = int(eligible_df["InvoiceNo"].nunique())

    basket_matrix = build_basket_matrix(eligible_df)

    logger.info("Running Apriori (min_support=%.4f, max_len=%d) ...", min_support, max_len)
    freq_itemsets = apriori(
        basket_matrix,
        min_support=min_support,
        use_colnames=True,
        max_len=max_len,
        low_memory=True,
    )

    if freq_itemsets.empty:
        raise ValueError(
            f"No frequent itemsets found at min_support={min_support}. Lower MIN_SUPPORT in python/config.py."
        )

    freq_itemsets["length"] = freq_itemsets["itemsets"].apply(len)
    freq_itemsets["basket_count"] = (freq_itemsets["support"] * total_baskets).round().astype(int)
    freq_itemsets["itemset_codes"] = freq_itemsets["itemsets"].apply(lambda s: " | ".join(sorted(s)))
    freq_itemsets["itemset_names"] = freq_itemsets["itemsets"].apply(
        lambda s: " + ".join(code_to_desc.get(c, c) for c in sorted(s))
    )

    logger.info("Found %d frequent itemsets. Generating association rules ...", len(freq_itemsets))
    rules = association_rules(freq_itemsets, metric="confidence", min_threshold=min_confidence)

    if not rules.empty:
        # Filter invalid or trivial rules: disjoint sets, lift threshold, non-empty sets
        valid_mask = (
            rules["antecedents"].apply(len).gt(0)
            & rules["consequents"].apply(len).gt(0)
            & rules.apply(lambda r: len(r["antecedents"] & r["consequents"]) == 0, axis=1)
            & (rules["lift"] >= min_lift)
        )
        rules = rules[valid_mask].copy()
        rules["antecedent_codes"] = rules["antecedents"].apply(lambda s: " | ".join(sorted(s)))
        rules["consequent_codes"] = rules["consequents"].apply(lambda s: " | ".join(sorted(s)))
        rules["antecedent_names"] = rules["antecedents"].apply(
            lambda s: " + ".join(code_to_desc.get(c, c) for c in sorted(s))
        )
        rules["consequent_names"] = rules["consequents"].apply(
            lambda s: " + ".join(code_to_desc.get(c, c) for c in sorted(s))
        )
        rules["rule_label"] = rules["antecedent_names"] + " -> " + rules["consequent_names"]
        rules["pair_basket_count"] = (rules["support"] * total_baskets).round().astype(int)
        rules["antecedent_len"] = rules["antecedents"].apply(len)
        rules["consequent_len"] = rules["consequents"].apply(len)
        rules = rules.sort_values(["lift", "confidence", "support"], ascending=[False, False, False]).reset_index(drop=True)

    # Save clean CSV exports
    freq_export = freq_itemsets[
        ["length", "itemset_codes", "itemset_names", "basket_count", "support"]
    ].sort_values(["support", "length"], ascending=[False, True])
    freq_export["support"] = freq_export["support"].round(8)
    freq_export.to_csv(config.FREQUENT_ITEMSETS_PATH, index=False)

    rules_cols = [
        "antecedent_codes",
        "antecedent_names",
        "consequent_codes",
        "consequent_names",
        "rule_label",
        "antecedent_len",
        "consequent_len",
        "pair_basket_count",
        "antecedent support",
        "consequent support",
        "support",
        "confidence",
        "lift",
        "leverage",
        "conviction",
    ]
    rules_export = rules[rules_cols].copy() if not rules.empty else pd.DataFrame(columns=rules_cols)
    rules_export = rules_export.rename(
        columns={
            "antecedent support": "antecedent_support",
            "consequent support": "consequent_support",
        }
    )
    for col in ["antecedent_support", "consequent_support", "support", "confidence", "lift", "leverage", "conviction"]:
        if col in rules_export.columns:
            rules_export[col] = pd.to_numeric(rules_export[col], errors="coerce").round(8)
    rules_export.to_csv(config.ASSOCIATION_RULES_PATH, index=False)

    logger.info(
        "Exported %d frequent itemsets and %d association rules (min_support=%.4f, min_confidence=%.2f, min_lift=%.2f).",
        len(freq_export),
        len(rules_export),
        min_support,
        min_confidence,
        min_lift,
    )
    return freq_export, rules_export


def generate_mba_charts(
    prod_freq_df: pd.DataFrame,
    rules_df: pd.DataFrame,
    top_pairs_df: pd.DataFrame,
) -> None:
    """Create publication-ready visualizations for exploratory & executive reporting."""
    sns.set_theme(style="whitegrid", context="notebook")
    config.SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Top 15 Best-Selling Products by Eligible Basket Frequency
    top15 = prod_freq_df.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6.5))
    bars = ax.barh(top15["DESCRIPTION"].str.slice(0, 42), top15["ELIGIBLE_BASKETS"], color="#1f4e79")
    ax.set_title("Top 15 Most Frequently Purchased Products (Eligible Multi-Item Baskets)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Number of Distinct Eligible Baskets")
    ax.set_ylabel("Product Description")
    for bar in bars:
        w = bar.get_width()
        ax.text(w + 15, bar.get_y() + bar.get_height() / 2, f"{int(w):,}", va="center", fontsize=9)
    plt.tight_layout()
    plt.savefig(config.SCREENSHOTS_DIR / "01_top_15_products.png", dpi=180)
    plt.close(fig)

    # 2. Top 10 Frequently Purchased Product Pairs
    if not top_pairs_df.empty:
        tp = top_pairs_df.head(10).iloc[::-1]
        labels = (tp["PRODUCT_A_DESC"].str.slice(0, 26) + " + " + tp["PRODUCT_B_DESC"].str.slice(0, 26))
        fig, ax = plt.subplots(figsize=(12, 6.5))
        bars = ax.barh(labels, tp["PAIR_BASKETS"], color="#2e75b6")
        ax.set_title("Top 10 Frequently Co-Purchased Product Pairs", fontsize=13, fontweight="bold", pad=12)
        ax.set_xlabel("Co-Occurrence Basket Count")
        for bar, lift_val, sup_val in zip(bars, tp["LIFT"], tp["SUPPORT_PAIR"]):
            w = bar.get_width()
            ax.text(w + 8, bar.get_y() + bar.get_height() / 2, f"{int(w):,} baskets (Sup: {sup_val:.2%}, Lift: {lift_val:.2f})", va="center", fontsize=8.5)
        ax.set_xlim(0, tp["PAIR_BASKETS"].max() * 1.35)
        plt.tight_layout()
        plt.savefig(config.SCREENSHOTS_DIR / "02_top_10_product_pairs.png", dpi=180)
        plt.close(fig)

    # 3. Support vs Confidence vs Lift Scatter Plot
    if not rules_df.empty:
        fig, ax = plt.subplots(figsize=(10, 6))
        sc = ax.scatter(
            rules_df["support"],
            rules_df["confidence"],
            c=rules_df["lift"],
            s=np.clip(rules_df["lift"] * 14, 30, 350),
            cmap="viridis",
            alpha=0.8,
            edgecolors="black",
            linewidth=0.4,
        )
        cbar = plt.colorbar(sc, ax=ax)
        cbar.set_label("Lift")
        ax.set_title("Association Rules: Support vs. Confidence (Colored & Sized by Lift)", fontsize=13, fontweight="bold", pad=12)
        ax.set_xlabel("Support")
        ax.set_ylabel("Confidence")
        plt.tight_layout()
        plt.savefig(config.SCREENSHOTS_DIR / "03_support_confidence_lift_scatter.png", dpi=180)
        plt.close(fig)

    # 4. Product Association Heatmap (1-to-1 Rules Lift Matrix among Top Products)
    if not rules_df.empty:
        single_rules = rules_df[(rules_df["antecedent_len"] == 1) & (rules_df["consequent_len"] == 1)].copy()
        if not single_rules.empty:
            top_items = (
                pd.concat([single_rules["antecedent_names"], single_rules["consequent_names"]])
                .value_counts()
                .head(14)
                .index.tolist()
            )
            sub = single_rules[
                single_rules["antecedent_names"].isin(top_items)
                & single_rules["consequent_names"].isin(top_items)
            ]
            if not sub.empty:
                pivot = sub.pivot_table(
                    index="antecedent_names",
                    columns="consequent_names",
                    values="lift",
                    aggfunc="max",
                )
                pivot.index = pivot.index.str.slice(0, 28)
                pivot.columns = pivot.columns.str.slice(0, 28)
                fig, ax = plt.subplots(figsize=(12, 9))
                sns.heatmap(pivot, annot=True, fmt=".2f", cmap="YlGnBu", linewidths=0.5, ax=ax, cbar_kws={"label": "Lift"})
                ax.set_title("Product Association Lift Heatmap (Top Associated Items)", fontsize=13, fontweight="bold", pad=12)
                ax.set_xlabel("Consequent Product")
                ax.set_ylabel("Antecedent Product")
                plt.xticks(rotation=40, ha="right", fontsize=8.5)
                plt.yticks(fontsize=8.5)
                plt.tight_layout()
                plt.savefig(config.SCREENSHOTS_DIR / "04_product_association_heatmap.png", dpi=180)
                plt.close(fig)

    logger.info("Saved MBA charts to %s", config.SCREENSHOTS_DIR)


def main() -> None:
    """Load processed data and execute Apriori mining."""
    cleaned_df = pd.read_csv(config.CLEANED_TRANSACTIONS_PATH, dtype={"InvoiceNo": str, "StockCode": str})
    eligible_df = pd.read_csv(config.ELIGIBLE_TRANSACTIONS_PATH, dtype={"InvoiceNo": str, "StockCode": str})
    dim_product_df = pd.read_csv(config.DIM_PRODUCT_PATH, dtype={"STOCK_CODE": str})

    prod_freq_df = compute_product_frequency(cleaned_df, eligible_df, dim_product_df)
    _, rules_df = run_apriori_mining(eligible_df, dim_product_df)
    top_pairs_df = pd.read_csv(config.TOP_10_PAIRS_PATH) if config.TOP_10_PAIRS_PATH.exists() else pd.DataFrame()
    generate_mba_charts(prod_freq_df, rules_df, top_pairs_df)


if __name__ == "__main__":
    main()

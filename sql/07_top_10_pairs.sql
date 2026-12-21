-- =============================================================================
-- File: sql/07_top_10_pairs.sql
-- Purpose: Retrieve Top 10 Frequently Purchased Product Pairs with Support,
--          Confidence, and Lift for Executive Reporting and Python Validation
-- =============================================================================

SELECT
    ROW_NUMBER() OVER (ORDER BY PAIR_BASKETS DESC, LIFT DESC) AS PAIR_RANK,
    PRODUCT_A_CODE,
    PRODUCT_A_DESC,
    PRODUCT_B_CODE,
    PRODUCT_B_DESC,
    PAIR_BASKETS,
    ELIGIBLE_BASKETS,
    SUPPORT_PAIR AS SUPPORT,
    CONFIDENCE_A_TO_B,
    CONFIDENCE_B_TO_A,
    LIFT
FROM VW_PRODUCT_PAIR_METRICS
WHERE SUPPORT_PAIR >= 0.015
ORDER BY PAIR_BASKETS DESC, LIFT DESC
FETCH FIRST 10 ROWS ONLY;

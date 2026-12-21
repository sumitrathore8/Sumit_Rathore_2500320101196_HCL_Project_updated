# Business Insights & Strategic Recommendations

## 1. Executive Summary
Across **18,402 cleaned invoices** (**£8,737,227.64** total revenue, **4,334** unique customers, **3,659** unique valid SKUs), **17,040** multi-item baskets (`>= 2` non-rare products) were eligible for Market Basket Analysis. Mining at `min_support = 0.015` (at least 256 co-occurring baskets), `min_confidence = 0.30`, and `min_lift = 1.20` uncovered **558 frequent itemsets** (405 singletons, 138 pairs, 15 triplets) and **278 actionable association rules**.

---

## 2. Most Frequently Co-Purchased Product Combinations
The highest-volume product pairs reflect **design-family and color-variant collecting** as well as functional matching sets:

1. **Jumbo Bags Collection (`JUMBO BAG PINK POLKADOT` + `JUMBO BAG RED RETROSPOT`)**
   - **546** co-occurring baskets (`3.20%` Support), `62.83%` confidence from Pink Polkadot → Red Retrospot, **Lift = 6.76**.
   - `JUMBO BAG VINTAGE DOILY` + `JUMBO BAG RED RETROSPOT` also ranks #8 (**468** baskets, Support `2.75%`, Lift `4.67`).
2. **Regency Teacup & Saucer Sets (`GREEN REGENCY TEACUP AND SAUCER` + `ROSES REGENCY TEACUP AND SAUCER`)**
   - **541** co-occurring baskets (`3.17%` Support), bidirectional confidence of **78.29%** (Green → Roses) and **69.36%** (Roses → Green), **Lift = 17.10**.
   - Expanding to 3-itemsets: `GREEN + ROSES REGENCY TEACUP AND SAUCER` strongly predicts `PINK REGENCY TEACUP AND SAUCER` (**390** baskets, `72.09%` confidence, **Lift = 22.29**), and `REGENCY CAKESTAND 3 TIER + GREEN REGENCY TEACUP` predicts `ROSES REGENCY TEACUP` (**312** baskets, `83.42%` confidence, **Lift = 18.22**).
3. **Retro Alarm Clocks (`ALARM CLOCK BAKELIKE GREEN` + `ALARM CLOCK BAKELIKE RED`)**
   - **530** co-occurring baskets (`3.11%` Support), `67.60%` confidence (Green → Red), **Lift = 13.13**.
4. **Lunch Bag Portfolio (`LUNCH BAG RED RETROSPOT` paired with `PINK POLKADOT`, `SUKI DESIGN`, `BLACK SKULL.`, `SPACEBOY DESIGN`)**
   - Four separate Top-10 pairs (**465 to 523** baskets each, Lift `6.25` to `7.44`), showing customers and small-shop buyers routinely purchase assorted lunch bag patterns together.
5. **Wooden Picture Frames (`WOODEN PICTURE FRAME WHITE FINISH` + `WOODEN FRAME ANTIQUE WHITE`)**
   - **468** co-occurring baskets (`2.75%` Support), **Lift = 11.28**.

---

## 3. Strongest Associations vs. Highest Lift (Correlation ≠ Volume, Correlation ≠ Causation)

### Strongest Association & Highest Lift Rules
- **Highest Lift Overall (`27.18`)**: `WOODEN HEART CHRISTMAS SCANDINAVIAN` ↔ `WOODEN STAR CHRISTMAS SCANDINAVIAN` (**319** baskets, `1.87%` Support, `73.84%` confidence Star → Heart).
- **Highest Multi-Item Lift (`22.41`)**: `REGENCY CAKESTAND 3 TIER + GREEN REGENCY TEACUP AND SAUCER` → `PINK REGENCY TEACUP AND SAUCER` (**271** baskets, `72.46%` confidence).
- **Highest Confidence (`89.45%`)**: `PINK REGENCY TEACUP AND SAUCER + ROSES REGENCY TEACUP AND SAUCER` → `GREEN REGENCY TEACUP AND SAUCER` (**390** baskets, **Lift = 22.06**).

### Critical Analytical Caveats
1. **High Lift Does Not Imply High Sales Volume**:
   - Notice `WOODEN HEART / STAR CHRISTMAS SCANDINAVIAN` has the highest Lift (`27.18`) because each item is relatively seasonal/specialized (`~2.5%–2.7%` individual support), yet they co-occur in **319** baskets—far fewer than `WHITE HANGING HEART T-LIGHT HOLDER` (**1,959** eligible baskets, `£100,547.45` revenue) or `JUMBO BAG` pairs (**546** baskets).
   - Conversely, universal bestsellers like `WHITE HANGING HEART T-LIGHT HOLDER` have high baseline support (`11.50%`), which mathematically caps their Lift against other high-support items even when total pair volume is large.
2. **Association Is Not Causation**:
   - A Lift of `17.10` between Green and Roses Regency Teacups does *not* prove that buying the green teacup *causes* a buyer to want the roses teacup. Rather, both reflect a latent customer intent (hosting afternoon tea, gifting coordinated tableware, or boutique wholesale restocking). Confounders such as seasonality (Q4 Christmas spikes) and wholesale multi-SKU buyers drive co-occurrence.

---

## 4. Actionable Retail & E-Commerce Recommendations

### 4.1 Cross-Selling & Recommendation Engine Rules
- **Cart & PDP "Complete the Set" Widgets**:
  - When a shopper views or adds `GREEN` or `ROSES REGENCY TEACUP AND SAUCER`, recommend the missing third color (`PINK`) and upsell the `REGENCY CAKESTAND 3 TIER` (backed by `74%–89%` confidence rules).
  - On `LUNCH BAG` or `JUMBO BAG` product pages, render a horizontal "Mix & Match Designs" carousel featuring the top co-occurring patterns (`PINK POLKADOT`, `SUKI DESIGN`, `VINTAGE DOILY`).
- **Two-Way Bundle Pricing**:
  - Bundle `WOODEN HEART` + `WOODEN STAR CHRISTMAS SCANDINAVIAN` as a Q4 seasonal ornament duo, and `WOODEN PICTURE FRAME WHITE FINISH` + `ANTIQUE WHITE` as a gallery-wall pair.

### 4.2 Store Layout, Merchandising & Inventory Planning
- **Physical Co-Placement & Warehouse Slotting**:
  - Slot `ALARM CLOCK BAKELIKE` color variants (`GREEN`, `RED`, `PINK`) and `LUNCH BAG` variants adjacent in fulfillment pick-paths to reduce picking travel time on multi-item orders.
- **Category & Seasonal Inventory Coupling**:
  - Forecast demand jointly for paired SKUs: a stockout in `ROSES REGENCY TEACUP` risks lost cross-sell attachment on `GREEN` and `PINK` variants.

### 4.3 Customer Experience Improvements
- Replacing generic "Best Sellers" pop-ups with **basket-aware recommendations** reduces search friction for boutique retailers and gift shoppers, increasing Average Order Value (`£474.80`) and Average Basket Size (`20.99` distinct items) without intrusive discounting.

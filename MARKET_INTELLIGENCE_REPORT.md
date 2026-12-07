# SMART FARM AI — Mandi Intelligence, Price Prediction & Best Selling Market Finder Report

## 1. Executive Summary
This document describes the architecture, data governance, econometric net-return optimization, experimental AI forecasting methodology, documented REST APIs, multilingual localization, and automated test coverage for the **AI-Based Mandi Intelligence, Market Price Prediction, and Best Selling Market Finder** integrated into **SMART FARM AI**.

---

## 2. Database Architecture (`database/models.py`)

Preserves all existing `MarketPriceRecord` and `MarketSearchLog` tables while adding 5 dedicated tables:

| Table | Purpose | Duplicate / Integrity Safeguard |
|---|---|---|
| `mandi_market_data` | Stores live API pulls and latest verified historical APMC snapshots with `is_live` flag, `data_source`, and `fetched_at` | `UniqueConstraint('state', 'district', 'market_name', 'commodity', 'arrival_date')` |
| `crop_price_history` | Chronological daily `min_price`, `max_price`, `modal_price`, `arrival_tonnes`, and weather context | `UniqueConstraint('market_name', 'commodity', 'price_date')` |
| `price_forecasts` | Stores experimental ML price forecast runs, walk-forward validation metrics (`MAE`, `RMSE`, `MAPE %`, `R²`), uncertainty bounds, and assumptions | `is_estimate = True` enforced in serialization |
| `farmer_market_preferences` | Stores each farmer's farm origin, preferred crop/market, vehicle type, freight rate, loading/handling, and other cost assumptions | One row per `user_id` (`unique=True`) |
| `market_price_alerts` | Stores farmer crop/market/target-price alerts (`gte` / `lte`) | Tracks `last_triggered_date` & `last_triggered_market` + `NotificationService` `dedup_key` |

---

## 3. Data Integrity & Source Attribution (Phase 1)
- **Authoritative Sources:** AGMARKNET / Directorate of Marketing & Inspection (DMI), `data.gov.in` Open Government Data REST API (`9ef84268-d588-465a-a308-a864a43d0070`), and Karnataka/Maharashtra APMC historical benchmarks already verified in `services/market_price_service.py`.
- **Zero Fake Live Prices:** When `DATA_GOV_API_KEY` is unconfigured or the live API times out, `sync_live_prices()` returns `live_fetched = False`, never generates synthetic live quotes, and marks displayed records with `is_live = False` plus a prominent UI warning noting the actual `arrival_date`.

---

## 4. Net Return Optimization & Best Selling Market Finder (Phases 2, 3, 6 & 7)
For each reporting market, **SMART FARM AI** computes:
$$\text{Expected Sale Revenue} = Q_{\text{quintals}} \times \text{Modal Price}$$
$$\text{Estimated Transport Cost} = (D_{\text{km}} \times R_{\text{vehicle/km}}) + C_{\text{loading/handling}}$$
$$\text{Estimated Net Return} = \text{Expected Sale Revenue} - \text{Estimated Transport Cost} - C_{\text{other}}$$

- **Geo-Distance Resolution:** Reuses `haversine_distance()` from `services/weather_service.py` across mapped Karnataka & Maharashtra APMC yard coordinates (`LOCATION_COORDS`) multiplied by a `1.18` rural road circuity factor when the farmer does not enter a custom distance.
- **Anti-Trap Market Selection:** The engine does **not** blindly select the highest modal price market; if long-haul transport erodes profit, it recommends the highest net-return market and explicitly explains the trade-off (modal price difference vs. transport savings).
- **Clear Input Separation:** Entered values (`quantity_quintals`, `cost_per_km`, `loading_handling_cost`, `other_costs`, optional manual distance) are explicitly separated from calculated estimates (`road distance`, `freight cost`, `expected revenue`, `estimated net return`), with all assumptions listed on screen.

---

## 5. Experimental AI Price Forecasting Methodology (Phase 5)
- **Models Evaluated:** `LinearRegression` and `RandomForestRegressor` (`scikit-learn`), plus a bounded carry-forward baseline when `< 5` historical points exist.
- **Feature Engineering (Strictly Past-Only):**
  `[day_index, lag_1_modal, lag_2_modal, rolling_2d_mean, weekday, month, lag_1_arrival_tonnes]`
- **No-Future-Leakage Validation:** Historical series are sorted strictly chronologically (`price_date ASC`), split at `70%` train / `30%` held-out validation, and evaluated strictly forward in time to report `MAE`, `RMSE`, `MAPE (%)`, and `R²` before refitting on the full series to generate the multi-day horizon (`1–14` days).
- **Uncertainty & Labeling:** Prediction bands scale with $\max(1.5 \times \text{RMSE}, 4\% \times P_{t}) \times (1 + 0.12 \times \text{step})$. Every output explicitly displays `Experimental Estimate — Not a Guaranteed Future Price`.

---

## 6. Price Alerts & Notification Integration (Phase 8)
- `evaluate_price_alerts(user_id)` checks active `MarketPriceAlert` subscriptions against latest `MandiMarketData` records.
- Uses `notification_service.dispatch_event_notification()` with unique `event_key = f"mandi_alert_{alert.id}_{market_slug}_{arrival_date}"` plus `last_triggered_date` checks so duplicate notifications are prevented.

---

## 7. Multilingual Support (Phase 10)
Translation bundles under `translations/{en,kn,mr,hi}.json` provide farmer-friendly labels under `market_intel.*` for **English**, **Kannada (`ಕನ್ನಡ`)**, **Marathi (`मराठी`)**, and **Hindi (`हिन्दी`)**.

---

## 8. Documented REST API Reference

| Endpoint | Method | Auth | Purpose |
|---|---|---|---|
| `/market-intelligence` | `GET` | Public / Farmer (extra features) | Responsive Market Intelligence dashboard |
| `/api/market-intel/prices` | `GET` | Public | Live/latest historical mandi prices with `is_live` and `status_warning` |
| `/api/market-intel/compare` | `GET` | Public | Cross-market comparison, transport costs & net-return recommendation |
| `/api/market-intel/history` | `GET` | Public | Chronological min/max/modal historical price series |
| `/api/market-intel/forecast` | `GET` | Public | Experimental ML forecast with walk-forward validation metrics |
| `/api/market-intel/transport-estimate` | `POST` | Public | Calculates distance, freight, total deductions & net return |
| `/api/market-intel/alerts` | `GET`, `POST` | Farmer (`@login_required`) | List or create target price alerts; triggers notification check |
| `/market-intelligence/preferences` | `POST` | Farmer (`@login_required`) | Save farmer origin & transport cost defaults |
| `/market-intelligence/alerts/<id>/delete` | `POST` | Farmer Owner (`403` otherwise) | Delete own price alert |

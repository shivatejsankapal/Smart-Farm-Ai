# Smart Irrigation and Water Management System (`SMART FARM AI`)

## 1. Overview
The Smart Irrigation and Water Management module extends **SMART FARM AI** with crop- and soil-specific soil moisture monitoring, FAO-56 water requirement estimation, weather-aware irrigation scheduling synchronized with the Farming Calendar and Notification Center, water usage analytics, verified water conservation guidance, and an authenticated REST API prepared for ESP32 / Arduino field hardware.

## 2. Architecture & Files Created/Updated
- **Database Models (`database/models.py`):**
  - `SoilMoistureReading`: Stores field soil moisture percentage, depth, optional microclimate readings, farm metadata, and strict source provenance (`reading_source = 'manual'` vs `'iot_sensor'`).
  - `IrrigationSchedule`: Tracks scheduled, completed, delayed, rescheduled, rain-skipped, and cancelled irrigations with links to `RegisteredCrop`, `CalendarActivity`, and `FarmerNotification`.
  - `WaterUsageLog`: Logs applied water volume (`liters`, estimated depth in `mm`) from manual entries or completed irrigation schedules.
  - `IoTSensorDevice`: Stores ESP32/Arduino hardware registrations with SHA-256 hashed API keys (`api_key_hash`) and honest status tracking (`awaiting_hardware` until live telemetry arrives).
- **Service Layer (`services/irrigation_service.py`):** `SmartIrrigationService`
- **Flask Blueprint (`routes/irrigation.py`):** `irrigation_bp` registered in `routes/__init__.py`
- **Responsive UI (`templates/irrigation_*.html` & `frontend/templates/irrigation_*.html`):**
  - `/irrigation` (`irrigation_dashboard.html`)
  - `/irrigation/moisture` (`irrigation_moisture.html`)
  - `/irrigation/scheduler` (`irrigation_scheduler.html`)
  - `/irrigation/water-usage` (`irrigation_water_usage.html`)
  - `/irrigation/conservation` (`irrigation_conservation.html`)
  - `/irrigation/iot` (`irrigation_iot.html`)

## 3. Agricultural & Hydrological Methodology

### 3.1 Crop- and Soil-Specific Moisture Thresholds (No Universal Threshold)
Instead of applying a single arbitrary moisture cutoff across all farms, the engine computes a dynamic irrigation trigger from soil hydraulic properties and crop Management Allowed Depletion (MAD):
$$\theta_{\text{trigger}} = \text{PWP}_{\text{soil}} + (1 - \text{MAD}_{\text{crop}}) \times (\text{FC}_{\text{soil}} - \text{PWP}_{\text{soil}})$$
- **Soil Hydraulic Profiles (`SOIL_HYDRAULIC_PROFILES`):** Field Capacity (FC) and Permanent Wilting Point (PWP) calibrated for Sandy Loam (FC 18%, PWP 7%), Red Soil (FC 24%, PWP 10%), Loamy/Alluvial Soil (FC 28%, PWP 13%), Clay Loam (FC 34%, PWP 17%), Black Cotton Vertisols (FC 42%, PWP 22%), and Laterite Soil (FC 22%, PWP 10%).
- **Moisture-Critical Growth Stage Adjustment:** During moisture-sensitive stages (`Flowering`, `Fruit/Grain Development`), the trigger rises by +2.0% volumetric moisture (capped below Field Capacity).

### 3.2 Water Requirement Estimation & Uncertainty
- **Equation:** $ET_c = K_c \times ET_0$ (FAO-56 Single Crop Coefficient method).
- **Reference Evapotranspiration ($ET_0$):** Estimated using a temperature- and humidity-adjusted proxy anchored to Indian semi-arid agro-meteorological ranges when full Penman-Monteith net radiation and anemometer data are absent. When live weather is unavailable, a documented baseline ($4.5\text{ mm/day}$) is used.
- **Effective Rainfall & Efficiency:** Deducts 70% of expected rainfall (capped at weekly crop demand) and divides by nominal irrigation method efficiency (Drip 88%, Sprinkler 75%, Borewell 65%, Furrow 60%, Canal 55%, Flood 50%).
- **Uncertainty Band:** All volume estimates explicitly display a $\pm 20\%$ uncertainty range, list all underlying assumptions, and state clearly that values are estimates rather than metered prescriptions.

## 4. Official Agricultural Sources
1. Allen, R.G., Pereira, L.S., Raes, D., & Smith, M. (1998). *Crop Evapotranspiration — Guidelines for Computing Crop Water Requirements*, FAO Irrigation and Drainage Paper No. 56.
2. Indian Council of Agricultural Research (ICAR) — *Handbook of Agriculture* & ICAR-IIWM (Indian Institute of Water Management, Bhubaneswar) Micro-Irrigation Guidelines.
3. ICAR-NBSS&LUP — *Soils of Karnataka for Land-Use Planning*.
4. University of Agricultural Sciences (UAS), Dharwad & Bangalore — *Package of Practices*.
5. National Committee on Plasticulture Applications in Horticulture (NCPAH) / Pradhan Mantri Krishi Sinchayee Yojana (PMKSY).

## 5. IoT Sensor REST API (`POST /api/irrigation/sensor/ingest`)
- **Authentication:** `X-Device-API-Key: <raw_one_time_key>` verified against SHA-256 `api_key_hash`.
- **Payload Validation:**
  - `device_uid` (required string)
  - `soil_moisture_pct` (required numeric, `0.0 <= x <= 100.0`)
  - `temperature_c` (optional numeric, `-15.0 <= x <= 65.0`)
  - `humidity_pct` (optional numeric, `0.0 <= x <= 100.0`)
  - `depth_cm` (optional integer, `1 <= x <= 200`)
- **Integrity Safeguard:** Physical sensors are never simulated; newly registered nodes remain `awaiting_hardware` until an actual authenticated POST succeeds.

## 6. Privacy & Safety Controls
- All farm, moisture, scheduling, water usage, and IoT node endpoints enforce `_farmer_only_route` (`@login_required` + user ownership verification; cross-user access returns `403 Forbidden`).
- Missing soil moisture or offline weather data triggers explicit warnings instead of fabricating readings.

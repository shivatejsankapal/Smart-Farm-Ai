# SMART FARM AI — AI-Powered Multi-Agent Farming Assistant Report

## 1. Architecture Overview
The Multi-Agent Farming Assistant connects **SMART FARM AI**'s existing domain modules through a deterministic Central Orchestrator (`MultiAgentAssistantService` in `services/multi_agent_assistant_service.py`) without duplicating existing ML models or creating autonomous unverified pipelines.

> **Transparency Disclosure:** The orchestrator routes farmer queries deterministically by intent and entity extraction into fixed backend module adapters. Agents do **not** act autonomously or execute risky farm/financial actions without explicit farmer confirmation.

---

## 2. Specialist Agent Responsibilities & Connected Modules

| Agent | Existing Module(s) Connected | Key Outputs & Safety Controls |
|---|---|---|
| **Crop Planning Agent** | `crop_recommendation_service`, `fertilizer_service`, `SoilRecord`, `PredictionHistory` | Runs Random Forest crop recommendation when NPK/pH exist, calculates fertilizer RDF, identifies missing soil lab fields without guessing |
| **Weather Agent** | `weather_service`, `smart_irrigation_service.get_live_weather_context` | Reports temperature, humidity, recent/48h forecast rain & active alerts; never invents live weather when offline |
| **Irrigation Agent** | `smart_irrigation_service`, `SoilMoistureReading` | Applies crop+soil specific thresholds (FAO-56 MAD & FC/PWP), estimates weekly volume ($\pm 20\%$ uncertainty), handles missing moisture cleanly |
| **Crop Protection Agent** | `disease_catalog_service`, `DiseaseDetectionRecord` | Matches symptom descriptions to verified plant pathology profiles & preventive IPM; **never** prescribes unsupported pesticide dosages; escalates to `/community/experts` or `/disease-detection` |
| **Market Intelligence Agent** | `mandi_intelligence_service`, `MandiMarketData` | Compares mandi modal rates and net return minus transport; distinguishes historical vs. live AGMARKNET records |
| **Financial Planning Agent** | `profit_estimation_service`, `FarmingExpense` | Summarizes farmer-entered `FarmingExpense` records or benchmark cultivation budgets without guaranteeing yield or profit |
| **Farming Calendar Agent** | `farming_calendar_service`, `CalendarActivity`, `IrrigationSchedule` | Surfaces pending tasks and prepares confirmation-gated reminders (`AgentProposedAction`) |

---

## 3. Explainability, Personalized Farm Memory & Confirmation System
- **Phase 6 Explainability:** Every agent card returns `recommendation`, `reason`, `data_used`, `data_source`, `last_updated`, `confidence_or_uncertainty`, `warnings`, `explanation_origin`, and `missing_information`.
- **Phase 4 Farm Memory:** Authenticated farmers' records (`Farm`, `SoilRecord`, `RegisteredCrop`, `SoilMoistureReading`, `CalendarActivity`, `SavedRecommendation`) are isolated by `user_id` and editable/deletable via `/api/multi-agent/memory/farm/<id>` (`403` for other accounts).
- **Phase 7 Confirmation-Gated Actions:** Actions (`create_reminder`, `add_irrigation`, `schedule_monitoring`, `save_recommendation`, `generate_report`) are saved as `pending_confirmation` in `agent_proposed_actions` and execute ONLY when the owning farmer explicitly calls `/api/multi-agent/actions/<id>/confirm`. Product purchases, chemical spraying, and financial transfers are never supported.

---

## 4. Documented APIs

| Endpoint | Method | Access | Purpose |
|---|---|---|---|
| `/ai-assistant` | `GET` | Public / Farmer (Farm Memory) | Conversational & Multilingual Voice Assistant UI (`en`, `kn`, `mr`, `hi`) |
| `/api/multi-agent/ask` | `POST` | Public (Rate-limited 30/min) | Routes query to relevant agents, logs telemetry, returns explainable cards & pending actions |
| `/api/multi-agent/actions/<id>/confirm` | `POST` | Farmer Owner (`401`/`403`) | Executes farmer-confirmed action |
| `/api/multi-agent/actions/<id>/cancel` | `POST` | Farmer Owner (`401`/`403`) | Cancels pending proposed action |
| `/api/multi-agent/memory` | `GET` | Authenticated Farmer (`401`) | Views saved Farm Memory |
| `/api/multi-agent/memory/farm/<id>` | `POST` | Farmer Owner (`403`) | Edits or deletes a saved farm |
| `/api/multi-agent/feedback` | `POST` | Public / Farmer | Records response helpfulness rating (`AgentFeedback`) |
| `/ai-assistant/admin` & `/api/multi-agent/admin/metrics` | `GET` | Admin (`@admin_required`, `403` for farmers) | Privacy-preserving agent telemetry, success/fail counts, latency, and errors |

---

## 5. Known Limitations
1. **Intent Routing:** Uses deterministic multilingual regex/keyword classification across English, Kannada, Marathi, and Hindi; highly ambiguous multi-sentence queries default cleanly to Crop Planning or multi-domain routing.
2. **Browser Speech APIs:** Web Speech API (`SpeechRecognition` & `speechSynthesis`) depends on browser support, HTTPS/localhost permissions, and regional OS voice packs; full text fallback is always active.
3. **No Autonomous Action Execution:** All calendar, irrigation, and saving actions wait for explicit user confirmation.

# SMART FARM AI — Farmer Community, Knowledge Sharing & Agricultural Expert Network Report

## 1. Overview
This report documents the **Farmer Community, Knowledge Sharing, and Agricultural Expert Network** module added to **SMART FARM AI**, preserving all existing farmer records, authentication, notification pipelines, multilingual translation bundles, and ML recommendation engines.

---

## 2. Implemented Database Tables (`database/models.py`)

| Table | Purpose | Integrity & Privacy Rules |
|---|---|---|
| `community_categories` | 11 core agricultural discussion categories (`Rice`, `Wheat`, `Sugarcane`, `Cotton`, `Maize`, `Pulses`, `Vegetables`, `Fruits`, `Organic farming`, `Irrigation`, `Soil management`) + admin-created groups | Unique slug & name |
| `expert_profiles` | Stores agricultural specialist credentials (`qualification`, `specialization`, `experience_years`, `organization`) | Defaults to `verification_status='pending'`; only `AdminUser` approval grants `approved` status |
| `community_posts` | Stores questions, experiences, photo posts, verified educational posts, and admin announcements | Exposes only display name & district region (never mobile number or email PII) |
| `community_comments` | Peer comments and nested replies (`parent_comment_id`) with helpful voting and author-marked helpful flag | Explicitly labeled unverified peer discussion |
| `expert_answers` | Official answers authored solely by administrator-approved `ExpertProfile` holders | Preserves original technical text verbatim |
| `community_likes` | Likes and helpful votes across posts, comments, and expert answers | `UniqueConstraint('user_id', 'target_type', 'target_id', 'vote_kind')` prevents duplicates |
| `community_bookmarks` | Saved discussions per farmer | `UniqueConstraint('user_id', 'post_id')` |
| `community_reports` | User moderation reports (`spam`, `misleading_claim`, `unsafe_chemical_advice`, `harassment`, `other`) | Auto-flags target after 3 pending reports |

---

## 3. Core Features & Safeguards

1. **Farmer Community & Q&A (Phases 1–3 & 10):**
   - Authenticated active farmers create posts/questions with categories, crop photos (`crop_growth`, `soil`, `pest`, `irrigation`), edit/delete strictly their own posts (`403` on others), search discussions, filter by language/category/type, and mark helpful answers.
2. **Agricultural Expert Network (Phase 4):**
   - Zero fake or pre-seeded verified experts. Real members apply at `/community/experts`, remain `pending` until reviewed by an Administrator at `/community/admin`, and only approved experts can post `ExpertAnswer` or verified `educational` posts.
3. **Photo Sharing Privacy & Validation (Phase 6):**
   - Accepts JPG/PNG/WEBP up to 5 MB, validates binary integrity via Pillow, strips all EXIF GPS/device metadata by re-encoding image pixels, and stores files under randomized UUID names in `static/uploads/community/`.
4. **Multilingual Community (Phase 7):**
   - Supports **English, Kannada, Marathi, and Hindi** via `translations/{en,kn,mr,hi}.json` (`community.*` keys). Technical agricultural guidance (`ExpertAnswer`) preserves original language text verbatim without automated lossy translation.
5. **Deduplicated Notifications (Phase 8):**
   - Dispatches `FarmerNotification` alerts via `NotificationService` for post comments, comment replies, verified expert answers, helpful marks/votes, and admin announcements using deterministic `event_key` deduplication.
6. **Moderation, Spam Filtering & Rate Limiting (Phase 9):**
   - Automated spam regex rejects promotional link floods/scam wording; safety heuristics auto-flag suspicious miracle/unsafe chemical claims into Admin Moderation; sliding-window hourly limits cap posts (10/hr), comments (30/hr), and reports (20/hr); administrators can remove content and suspend/reactivate accounts (`User.is_active`).

---

## 4. Known Limitations & Future Improvements
- **Limitation 1 (Static Keyword Heuristics):** Current spam/misleading-claim detection uses deterministic regex heuristics; subtle local-language misinformation still relies on user reports and administrator review.
- **Limitation 2 (Manual Expert Verification):** Expert credential verification requires administrator review rather than automated ICAR/KVK registry integration.
- **Future Improvements:**
  - Integrate human-reviewed bilingual glossaries for technical terminology (preserving pesticide dosage and scientific units).
  - Add direct linking from AI Disease Detection / Soil Health results into pre-tagged community expert questions.
  - Add push notifications (Web Push via existing `PushSubscription` infrastructure) for instant expert answer alerts.

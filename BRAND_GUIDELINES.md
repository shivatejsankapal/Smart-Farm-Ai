# SMART FARM AI — Brand & Design Guidelines

## 1. Brand Introduction

- **Brand Name:** SMART FARM AI
- **Tagline:** *Empowering Farmers with Artificial Intelligence*
- **Supported Languages:** English, Kannada (ಕನ್ನಡ), Marathi (मराठी), and Hindi (हिन्दी)
- **Mission:** Deliver clear, practical, multilingual artificial intelligence and agronomic decision-support tools to local Indian farmers—helping them select suitable crops, manage soil fertility and water, spot crop diseases early, and discover fair markets.
- **Vision:** A resilient agricultural ecosystem where every smallholder farmer, regardless of language or connectivity, has trustworthy science-backed farming intelligence in their pocket.
- **Design Ethos:** Farmer-friendly, calm, practical, transparent, and trustworthy. Clean agricultural greens paired with natural field whites and readable contrast—avoiding visual clutter, jargon, or futuristic hype.

---

## 2. Logo System & Usage Rules

All official vector brand marks reside in [`assets/brand/`](assets/brand/) and are served by Flask from [`frontend/static/brand/`](frontend/static/brand/).

| Asset | Purpose | Recommended Background | Minimum Size |
| :--- | :--- | :--- | :--- |
| `logo.svg` | Main brand emblem (rounded shield, twin leaves, field terraces, amber AI node) | Light (`#F5F9F4`, `#FFFFFF`) or soft neutral surfaces | `40px` height |
| `logo-square.svg` | Circular/square badge for navbar brand mark, mobile header, and profile cards | Light or elevated white pill/container | `32px` × `32px` |
| `logo-horizontal.svg` | Primary lockup for pitch decks, documentation headers, and wide banners | `#FFFFFF` or `#F5F9F4` | `180px` width |
| `logo-monochrome.svg` | Single-color dark mark (`#1B4332`) for print documents, monochrome PDFs, and light stamps | White / off-white paper | `28px` height |
| `logo-monochrome-light.svg` | Single-color white mark (`#FFFFFF`) for dark green headers, footers, and admin banners | `#1B4332` or `#2D6A4F` | `28px` height |
| `app-icon.svg` | Adaptive launcher icon (`512×512`) and Play Store listing artwork source | Full-bleed adaptive mask | `48dp` (`48px`) |
| `favicon.svg` | High-contrast simplified browser tab emblem | Light/dark browser chrome | `16px` × `16px` |
| `splash-screen.svg` | Mobile portrait startup screen (`1080×1920`) | Soft green gradient (`#F5F9F4` → `#D8F3DC`) | Portrait mobile |

### Logo Do's and Don'ts
- **Clear Space:** Maintain at least `0.25 × emblem width` padding around all sides of the mark.
- **Dark Backgrounds:** Never place the green full-color `logo.svg` directly on dark green (`#1B4332`) without a white container; use `logo-monochrome-light.svg` or `logo-square.svg` inside a white badge.
- **Do Not:** Stretch, skew, rotate, recolor with neon tones, or drop-shadow-blur the vector paths.

---

## 3. Accessible Color System (`assets/brand/tokens.css`)

Defined as reusable CSS custom properties in [`assets/brand/tokens.css`](assets/brand/tokens.css) (loaded via `/static/brand/tokens.css`):

| Token | Hex Value | Role | Accessibility Notes |
| :--- | :--- | :--- | :--- |
| `--sf-primary` | `#198754` | Primary interactive CTA buttons, active tabs, PWA theme-color | `4.54:1` contrast with `#FFFFFF` text (AA) |
| `--sf-primary-deep` | `#1B4332` | Navigation bar gradient, admin sidebar header, high-emphasis dark green | `11.1:1` contrast with `#FFFFFF` text (AAA) |
| `--sf-secondary` | `#2D6A4F` | Supporting gradient & secondary highlights | `6.5:1` with `#FFFFFF` |
| `--sf-primary-light` | `#E8F5E9` | Hover fills, hero wash, tinted callouts | Used with `#143617` dark text |
| `--sf-mint` | `#95D5B2` | Decorative leaf accents on dark surfaces | Accent only |
| `--sf-accent` | `#D97706` | Harvest amber accent, top AI node, attention badges | Paired cleanly with `#FEF3C7` pill fill |
| `--sf-bg-canvas` | `#F5F9F4` | Default page canvas (soft glare-free outdoor-friendly off-white) | Low eye strain under sunlight |
| `--sf-bg-surface` | `#FFFFFF` | Cards, forms, modals, tables | Clean separation via `--sf-border` (`#D4E4D8`) |
| `--sf-text-primary` | `#143617` | Display & section headings | `>11:1` contrast on white |
| `--sf-text-body` | `#263238` | Body copy and form inputs | `>12:1` contrast on white |
| `--sf-text-muted` | `#526860` | Captions, timestamps, helper hints | `>=5.4:1` contrast on white (AA) |
| `--sf-success` | `#15803D` | Verified positive actions / optimal status | Paired with `#DCFCE7` |
| `--sf-warning` | `#B45309` | Weather alerts / offline stale cache badge | Paired with `#FEF3C7` |
| `--sf-danger` | `#B91C1C` | Destructive actions / critical crop stress warnings | Paired with `#FEE2E2` |
| `--sf-info` | `#0369A1` | Advisory / irrigation weather info badges | Paired with `#E0F2FE` |

---

## 4. Typography & Multilingual Legibility

- **Font Stack (`--sf-font-sans`):** `'Segoe UI', 'Noto Sans', 'Noto Sans Kannada', 'Noto Sans Devanagari', system-ui, -apple-system, sans-serif`
- **Multi-script Support:** Explicit fallback coverage ensures Latin (English), Kannada (`ಕನ್ನಡ`), and Devanagari (`मराठी`, `हिन्दी`) glyphs render evenly without clipped matras or vowel signs.
- **Scale & Line Height:**
  - Page Titles (`h1`/`h2`): Bold (`700–800`), line-height `1.2`
  - Card & Form Headings (`h4`/`h5`): Semibold/Bold (`600–700`)
  - Body & Form Labels: Minimum `16px` (`1rem`), line-height `1.6` for comfortable reading on entry-level Android screens outdoors.

---

## 5. Brand Voice & Accuracy Commitment

- **Simple & Direct:** Prefer plain agricultural terms (*"Soil Nitrogen (N)"*, *"Irrigation may be needed"*) over technical ML jargon.
- **Respectful Multilingual Tone:** Localized greetings and advisory responses adapt naturally to Kannada, Marathi, Hindi, and English.
- **Transparent & Honest:** Always display clear agronomic disclaimers stating that AI outputs are decision-support recommendations and must be verified with local Krishi Vigyan Kendra (KVK) experts or certified Soil Health Cards before major field or financial decisions. Never fabricate yield guarantees or market returns.

---

## 6. Icon, PWA & Mobile Interface Rules

- **Touch Targets:** Primary action cards and mobile navigation buttons maintain at least `44×44px` (`min-height` padding) for thumb-friendly field use.
- **PWA & Android Icons:** Generated identically from the SMART FARM AI emblem across `frontend/static/icons/icon-{72,96,128,144,152,192,384,512}x*.png` and `mobile-android/android/app/src/main/res/mipmap-{mdpi,hdpi,xhdpi,xxhdpi,xxxhdpi}/ic_launcher*.png`.
- **Loading & Offline Feedback:** Show `#sfSplashLoader` or connection status banners (`Online`, `Offline Mode`, `Cached — Outdated` when `>= 24h` old) cleanly so farmers never mistake cached offline data for live telemetry.

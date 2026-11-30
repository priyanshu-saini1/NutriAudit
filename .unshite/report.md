# Unshite My Site — NutriAudit Review

- **Date:** 2026-11-30
- **Preview URL:** `http://127.0.0.1:4173` (production build `frontend/dist` proxied with local FastAPI backend on `127.0.0.1:8000`)
- **Routes checked:** `/` (`HomePage` — Barcode Number + Camera Scan tabs), `/audit/8902579103057` (Frooti, beverage per `100ml`), `/audit/8901058000290` (Maggi, solid per `100g`)
- **Viewports checked:** `1440×900` (desktop) and `390×844` (mobile), reloaded in fresh contexts between sizes

---

## AI Slop Score (Before → After Group 1 Fixes)

- **Home (`/`):** **92 → 92 (`Looks designed`)** — only `generic-font` (`-8` pts, Inter across headings & body; Group 2 item untouched per scope)
- **Product Audit (`/audit/8902579103057` Frooti & `/audit/8901058000290` Maggi):** **84 → 84 (`A few AI tells`)** — `generic-font` (`-8` pts) and `no-photos` (`-8` pts, pack thumbnail is `64×64` px vs probe's `160×120` px threshold)

---

## Broken Details (Fixed vs. Open)

### Fixed (Group 1 Mistakes Verified)

1. **Truncated Top-3 ingredient text (`clipped-text` on desktop `/audit/8901058000290`):**
   - **Where:** `frontend/src/components/audit/RealitySummaryCard.tsx` (lines 116–120).
   - **Change:** Removed `truncate` from the list row and label so `"NOODLES: Refined wheat flour (Maida)"` wraps cleanly (`min-w-0 break-words leading-snug`).
   - **Verified:** `qa-probe` now reports **0 `clipped-text`** issues on both `1440×900` and `390×844`, and `audit_solid_1440_full.png` shows the full ingredient name.

2. **Browser `404` console error on `/` (`1440×900`):**
   - **Where:** `frontend/index.html`.
   - **Change:** Added `<link rel="icon" type="image/svg+xml" href="/favicon.svg" />` pointing to existing `frontend/public/favicon.svg`.
   - **Verified:** `consoleErrors: []` and `httpErrors: []` across all desktop and mobile runs.

3. **Mobile orphaned word in `NOVABadge` (`390×844`):**
   - **Where:** `frontend/src/components/audit/NOVABadge.tsx` (line 42).
   - **Change:** Added `text-balance` (`text-wrap: balance`) on the `<h2>` heading (`"NOVA 4 · Ultra-Processed Formulation"`).
   - **Verified:** Visually verified in `audit_solid_390_full.png`: line 2 now displays `"Processed Formulation"` (2 balanced words). *(Note: `qa-probe` still logs `headline-orphan` because its line-grouping heuristic inspects `Range.getClientRects()[0]` on the hyphenated `"Ultra-Processed"` token.)*

### Open (Not Changed — Awaiting Design Decision if Desired)

- **`generic-font` (`-8` pts):** Headings and body still use `Inter` (`frontend/src/index.css`). Needs approval to pair a self-hosted display typeface.
- **`hero-headline-weak` & desktop `/` empty lower half:** Home `<h1>` is `30px` (`frontend/src/pages/HomePage.tsx`) with ~430 px whitespace below the card at `1440×900`. Needs layout/copy approval before editing.
- **`text-too-dark` (`#1A1A2E`):** Intentional dark navy brand ink triggers `qa-probe`'s `< #2A2A2A` luminance check (`L < 0.022`).
- **`first-screen-weight` (`102 KB` JS on `/`):** React/Router/Query/Lucide app bundle (`html5-qrcode` already lazy-loads cleanly).
- **`no-photos` (`-8` pts on `/audit/:barcode`):** Real OFF product thumbnails load cleanly at `64×64` px inside the compact header card.

---

## Before / After Evidence

No before/after widgets on this site.

---

## Worth a Second Look

- **`slop-probe` style notes:** `0` triggered (`eyebrows`, `tracked-caps`, `accent-word` all absent/below threshold).

---

## Checked and Fine

- **Header (`Header.tsx`):** Clean sticky brand header with zero overlap (`0` `header-covers-heading`) on desktop and mobile.
- **Home Lookup (`HomePage.tsx`, `BarcodeEntry.tsx`, `BarcodeCamera.tsx`):** `Barcode Number` (default) and `Camera Scan` work with validation alerts and zero console errors or horizontal overflow.
- **Audit Results (`AuditPage.tsx`):** Frooti (`100ml`, 6 additives, >11.25g sugar alert) and Maggi (`100g`, unwrapped Top-3 ingredients, 7 additives, 5 allergens) render cleanly at `1440×900` and `390×844` with `0` `broken-image`, `0` `horizontal-overflow`, and `0` `text-over-photo-contrast`.
- **Footer (`AppShell.tsx`):** Readable contrast and clean alignment on both viewports.

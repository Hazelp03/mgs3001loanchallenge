# GoChina — Design Spec
**Date:** 2026-05-19  
**Status:** Approved

---

## 1. Overview

GoChina is an integrated AI-powered travel assistant for European tourists (ages 20–40) visiting China. It covers the full trip lifecycle: planning an itinerary before arrival, translating menus and signs during the trip, generating bilingual communication cards, and providing practical toolkit articles.

The defining characteristic is integration: itinerary items link directly to translation and card generation, and user preferences (dietary needs, pace, budget) flow through all modules automatically.

---

## 2. Scope

**In scope (mandatory MVP):**
- Itinerary planning module (day-by-day plans via Claude)
- Restaurant and menu translator (OCR via Claude Vision)
- Daily translation module (signs, notices, screenshots)
- Voice and text communication input
- Bilingual communication card generator and library
- Practical toolkit UI (static articles: payment, transport, etiquette, emergency)
- User accounts with saved trips, cards, and preferences
- Full database covering all entities

**Out of scope for MVP:**
- Booking and payment integration
- Full offline support
- Dialect-specific audio
- Live traffic or real-time opening hours
- Text-to-speech for Chinese cards (optional, post-MVP)

---

## 3. Tech Stack

| Layer | Choice |
|---|---|
| Framework | Next.js 15 (App Router), TypeScript |
| Styling | Tailwind CSS + shadcn/ui |
| Auth | Supabase Auth (email + OAuth) |
| Database | Supabase Postgres |
| File storage | Supabase Storage (OCR image uploads) |
| AI | Claude Sonnet 4.6 (text + vision) via Anthropic SDK |
| Deployment | Vercel |

All AI calls are made server-side from Next.js API routes. The Anthropic API key is never exposed to the client.

---

## 4. Pages & Navigation

```
/                     Landing page (hero, features, CTA)
/auth                 Login / sign up
/dashboard            My Trips list
/trip/new             New trip setup wizard
/trip/[id]            Trip Hub — four tabs:
  ├── Canvas          Day-by-day itinerary
  ├── Translate       OCR / text / voice translation
  ├── Cards           Communication cards for this trip
  └── Summary         Full overview + export
/cards                Global saved cards library
/toolkit              Practical guide articles
```

### Integration points

- **Canvas → Cards**: Any itinerary item (restaurant, hotel, taxi stop) has an inline "Card" button that pre-fills the card generator with the scenario and venue name.
- **Canvas → Translate**: Restaurant items have a "Menu" button that opens the OCR translator pre-labelled with that venue.
- **Preferences → everywhere**: Dietary needs and allergies set during trip setup automatically apply to OCR allergy warnings and card generation prompts.
- **Cards → reuse**: Saved cards persist in `/cards` and pre-fill matching fields when the same scenario recurs.

---

## 5. Database Schema (Supabase Postgres)

```sql
-- Managed by Supabase Auth
users (id, email, preferences JSONB)
-- preferences: { dietary: [], pace: "moderate", budget: "mid", language: "en" }

trips (
  id, user_id, city, start_date, end_date,
  traveler_count, interests TEXT[],
  hotel_location, must_see TEXT[],
  status, created_at
)

itinerary_days (id, trip_id, day_number, date)

itinerary_items (
  id, day_id, type TEXT,  -- poi | meal | transport | free
  name, time_block, duration_mins,
  notes, address, tags TEXT[],
  linked_card_id  -- nullable; set when user generates a card from this item
)

translation_requests (
  id, trip_id, user_id,
  input_type TEXT,  -- image | text | voice
  raw_input TEXT, image_url TEXT,
  result JSONB, created_at
)

communication_cards (
  id, user_id, trip_id,  -- trip_id nullable; cards created from /cards have no trip
  scenario TEXT,  -- restaurant | taxi | hotel | directions | payment | allergy | custom
  chinese_text, english_text, pinyin,
  usage_tip, saved BOOLEAN, created_at
)

toolkit_articles (
  id, category TEXT, title, content TEXT,
  display_order INT
)
```

---

## 6. AI / LLM Workflows

All Claude calls use structured JSON outputs. Each API route validates required fields and retries once on malformed responses.

### Itinerary generation (`POST /api/trip/generate`)
- Input: city, dates, traveler_count, interests, pace, budget, dietary, hotel_location, must_see
- Prompt: structured system prompt → Claude returns `{ days: [{ day_number, date, items: [...] }] }`
- Streaming: days streamed and inserted into Supabase incrementally
- Each item includes: name, type, time_block, duration, notes, address, tags

### OCR translation (`POST /api/translate/image`)
- Input: image uploaded to Supabase Storage → URL passed to Claude Vision
- Claude Vision returns: `{ items: [{ original, translation, explanation, allergy_flag }] }`
- Allergy flags cross-referenced against user preferences
- Result saved to `translation_requests`

### Text / voice translation (`POST /api/translate/text`)
- Input: text string (voice converted to text client-side via Web Speech API)
- Claude returns: `{ chinese, english, pinyin, context_note }`

### Communication card generation (`POST /api/cards/generate`)
- Input: scenario, context (venue name, dietary needs, destination, etc.)
- Claude returns: `{ chinese_text, english_text, pinyin, usage_tip }`
- User can edit before saving to `communication_cards`

### Request router
Each API route handles one intent type. No shared router needed — Next.js routes act as the dispatcher.

---

## 7. Visual Design

**Theme:** Warm Cultural  
**Base:** Cream white `#fdf6ee`  
**Primary accent:** Deep red `#c0392b`  
**Secondary accent:** Warm gold / amber borders `#e0c09a`  
**Text:** Charcoal `#222` on light, white on red headers  
**Cards:** White with red border, red scenario header strip

### Trip Hub layout
- Top navbar: logo left, trip context centre, user avatar right (red background)
- Tab bar: Canvas / Translate / Cards / Summary (cream background, red active indicator)
- Canvas tab: narrow day-selector sidebar (left) + time-blocked item list (right)
- Each item shows: time, name, brief notes, inline action buttons (Menu / Card)
- "+" row at bottom for adding items or regenerating the day

### Communication card format
- Large Chinese text (≥28px) — readable at arm's length
- English back-translation (14px)
- Pinyin in red (12px)
- Usage tip in cream box (11px)
- Scenario label in red header strip
- Save toggle top-right

---

## 8. Error Handling & Validation

- All Claude responses validated for required fields before saving to DB; malformed responses trigger one retry
- OCR images validated for size (max 10 MB) and type (jpeg/png/webp) before upload
- Itinerary generation shows skeleton UI while streaming; partial failures surface per-day without blocking the rest
- Supabase RLS policies ensure users can only read/write their own trips, cards, and translation requests
- ANTHROPIC_API_KEY stored in Vercel environment variables, never sent to client

---

## 9. Out of Scope (confirmed)

- Real-time booking or payment flows
- Full offline mode / service worker caching
- Dialect audio or region-specific wording
- Map or route display
- Production-grade translation verification / confidence scores
- Admin CMS for toolkit articles (seeded via migration script)

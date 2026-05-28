# GoChina App Shell Implementation Plan

## 1. App Shell Goal

Create a minimal shared Next.js App Router shell that both workstreams can build inside later.

This is a Phase 0 shell plan based on `gochina-background.md` and the required routes in the Codex prompt. It intentionally keeps the flat six-route structure for the first shared skeleton:

```text
/
/dashboard
/planner
/assistant
/cards
/toolkit
```

Do not implement planner logic, LLM calls, OCR, speech-to-text, Supabase, authentication, database, file upload backend, full trip hub routing, or polished final UI.

The shell should provide routing, simple layout, feature mount points, shared types, minimal mock data, and ownership boundaries.

## 2. Route Plan

| Route | Purpose | Owner |
|---|---|---|
| `/` | Landing placeholder explaining GoChina and the two core features | Planner + App Structure |
| `/dashboard` | Placeholder hub for trips, planner entry, and assistant entry | Planner + App Structure |
| `/planner` | AI Travel Planner mount point | Planner + App Structure |
| `/assistant` | Communication Card Assistant workflow mount point | Communication Card Assistant |
| `/cards` | Saved communication cards placeholder | Communication Card Assistant |
| `/toolkit` | Static support/toolkit placeholder | Communication Card Assistant, if needed |

Use one shared `AppShell` layout for all routes.

Navigation should be mobile-first without becoming mobile-only:

- mobile: compact bottom or sticky navigation for primary app routes
- desktop: simple top navigation or header navigation
- all touch targets should be at least `44px` high/wide

Do not add `/auth`, `/trip/new`, or `/trip/[id]` in this shell stage. Those belong to a later product architecture phase.

## 3. Folder Structure

```text
app/
  globals.css
  layout.tsx
  loading.tsx
  error.tsx
  not-found.tsx
  page.tsx
  dashboard/page.tsx
  planner/page.tsx
  assistant/page.tsx
  cards/page.tsx
  toolkit/page.tsx

components/
  layout/
    AppShell.tsx
    MainNav.tsx
  shared/
    PlaceholderPanel.tsx

features/
  planner/
    PlannerMount.tsx
  assistant/
    AssistantMount.tsx
  cards/
    CardsMount.tsx
  toolkit/
    ToolkitMount.tsx

types/
  gochina.ts

lib/
  mock-data.ts
```

If no Next.js app exists yet, scaffold a minimal Next.js + TypeScript + Tailwind project first, then add this structure.

Use `globals.css` only for base Tailwind styles and minimal theme tokens. Avoid final visual polish.

## 4. Module Boundaries

Planner + App Structure team owns:

- `app/`
- `components/layout/`
- `components/shared/`
- `features/planner/`
- shared routing and shell consistency

Communication Card Assistant team owns:

- `features/assistant/`
- `features/cards/`
- `features/toolkit/` if toolkit supports assistant workflows

Shared ownership:

- `types/gochina.ts`
- `lib/mock-data.ts`

Feature integration pattern:

- Each feature team exports one page-level mount component from its `features/<name>/` folder.
- The App Structure team imports those mount components into the matching `app/**/page.tsx` route.
- Mount components receive mock data through props.
- Mount components should not call APIs, own cross-app routing, or introduce global state.

Changes to shared files should be small and reviewed by both workstreams.

## 5. Shared Types

Create simple TypeScript types only for future alignment:

```text
TripPreference
ItineraryDay
ItineraryItem
AssistantScenario
AssistantInputType
TranslationItem
SelectedElement
CommunicationCard
AssistantSessionSummary
ToolkitArticle
```

Keep fields minimal and mock-friendly.

Recommended type policy:

- Define only fields needed for placeholders and mock data.
- Prefer plain string unions for scenarios and input types.
- Do not model database rows, authentication users, Supabase tables, storage objects, or full API validation.
- Keep assistant workflow types lightweight so the assistant team can refine them later.

## 6. Mock Data

Add minimal local mock data in `lib/mock-data.ts`:

- one sample itinerary day with 1-2 itinerary items
- one sample translation item
- one sample communication card
- one sample saved card
- 1-2 toolkit article summaries

Mock data is only for rendering placeholders and agreeing on data shape.

Rules:

- no persistence
- no network requests
- no database simulation
- no upload flow
- no mock API server
- no component should depend on multiple records or hard-coded mock IDs

Placeholder data may include a simple status value such as `"pending"` or `"mocked"` so the shell can show handoff state without implementing real feature workflows.

## 7. Future API Integration Points

Reserve these future endpoints in comments/docs/types only.

Do not create real API route handlers in this shell stage.

```text
POST /api/planner/generate

POST /api/assistant/image
POST /api/assistant/text
POST /api/assistant/card
POST /api/assistant/summary
```

Planner mount should be shaped so it can later call `/api/planner/generate`.

Assistant mount should be shaped around the future workflow:

```text
Input -> Translation / Explanation -> Select Elements -> Communication Card -> Summary
```

Endpoint names may be revisited during the later API implementation phase. For now, they are only documented integration placeholders.

## 8. Implementation Order

1. Scaffold a minimal Next.js App Router app if needed.
2. Configure TypeScript, Tailwind, `globals.css`, and minimal warm theme tokens.
3. Add shared types in `types/gochina.ts`.
4. Add minimal mock data in `lib/mock-data.ts`.
5. Add `AppShell`, `MainNav`, and `PlaceholderPanel`.
6. Add shell-level `loading.tsx`, `error.tsx`, and `not-found.tsx`.
7. Add feature mount components for planner, assistant, cards, and toolkit.
8. Add route pages for `/`, `/dashboard`, `/planner`, `/assistant`, `/cards`, and `/toolkit`.
9. Wire pages to mount components and mock data.
10. Run typecheck/build and manually confirm all six routes render.

## 9. Acceptance Criteria

- All six required routes exist and render without errors.
- The app has one shared shell layout and consistent navigation.
- Navigation works on mobile and desktop without forcing desktop into a phone-sized frame.
- Layout uses semantic landmarks such as `<main>` and `<nav>`.
- Interactive shell controls have at least `44px` touch targets.
- Planner and Communication Card Assistant have clear feature mount points.
- Folder ownership is clear for both workstreams.
- Shared TypeScript types exist and are usable by both modules.
- Mock data exists locally and does not depend on external services.
- `tsc --noEmit` and `next build` pass after implementation.
- No real planner agent, LLM call, OCR, speech-to-text, Supabase, authentication, database, upload backend, API route handler, or polished final UI is implemented.


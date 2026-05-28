# Gemini Frontend Review Prompt: GoChina App Shell Plan

You are reviewing the frontend/UI direction for a minimal App Shell plan for a student MVP project called GoChina.

Your role is an external frontend and UX reviewer. Do not write the full implementation. Do not design a polished final product. Provide practical frontend guidance that Codex can use before implementation starts.

## Project Context

GoChina is a GenAI course MVP for international visitors traveling in China, especially first-time or low-experience European tourists aged around 20-40.

The MVP has two core product features:

1. AI Travel Planner
2. Communication Card Assistant

The current task is only the shared App Shell / project skeleton. The UI should be clean and useful, but not final-polished.

Important boundaries:

- Do not propose real planner-agent UI.
- Do not propose real LLM, OCR, speech-to-text, Supabase, authentication, database, upload backend, or final production UI.
- Keep the UI focused on route placeholders, navigation, mount points, mock data display, and team handoff clarity.
- Toolkit is a secondary support section, not a core product feature.

## Frontend Review Goals

Please review the plan for:

- Overall app shell layout direction
- Navigation clarity across the six routes
- Whether `/planner` and `/assistant` have clear feature mount points
- Placeholder component structure
- Component hierarchy for a minimal Next.js + TypeScript + Tailwind implementation
- Responsive behavior for desktop and mobile
- Accessibility basics
- Empty/loading/error placeholder states only where useful
- Whether the plan avoids over-designing the final UI too early
- Whether the folder structure supports future UI growth

## Output Format

Return your review in Markdown with these sections:

1. Frontend Verdict
2. Recommended Shell Layout
3. Component Hierarchy Suggestions
4. Responsive And Accessibility Notes
5. What To Avoid
6. Concrete Plan Edits For Codex

Keep the feedback concise and execution-oriented. Do not write full implementation code.

## Plan To Review

```markdown
# GoChina App Shell Implementation Plan

## 1. App Shell Goal

Create a minimal shared Next.js App Router shell that both workstreams can build inside later.

The shell should provide routing, layout, feature mount points, shared types, mock placeholders, and clear ownership only.

Do not implement planner logic, LLM calls, OCR, speech-to-text, Supabase, authentication, database, file upload backend, or polished final UI.

## 2. Route Plan

| Route | Purpose | Owner |
|---|---|---|
| `/` | Landing placeholder explaining GoChina and the two core features | Planner + App Structure |
| `/dashboard` | Placeholder hub for trips, planner entry, and assistant entry | Planner + App Structure |
| `/planner` | AI Travel Planner mount point | Planner + App Structure |
| `/assistant` | Communication Card Assistant workflow mount point | Communication Card Assistant |
| `/cards` | Saved communication cards placeholder | Communication Card Assistant |
| `/toolkit` | Static support/toolkit placeholder | Communication Card Assistant, if needed |

Use one shared layout with top navigation and a main content area across all routes.

## 3. Folder Structure

```text
app/
  layout.tsx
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

Do not model database rows, authentication users, Supabase tables, storage objects, or full API validation yet.

## 6. Mock Data

Add minimal local mock data in `lib/mock-data.ts`:

- one sample itinerary day with 2-3 itinerary items
- one sample translation item
- one sample communication card
- one sample saved card
- 3-5 toolkit article summaries

Mock data is only for rendering placeholders and agreeing on data shape.

No persistence, network request, database, upload flow, or API mock server is needed.

## 7. Future API Integration Points

Reserve these future endpoints in comments/docs/types only.

Do not implement real API routes yet.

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

## 8. Implementation Order

1. Scaffold minimal Next.js App Router app if needed.
2. Add shared route pages for `/`, `/dashboard`, `/planner`, `/assistant`, `/cards`, and `/toolkit`.
3. Add `AppShell` and `MainNav` layout components.
4. Add feature mount components for planner, assistant, cards, and toolkit.
5. Add shared types in `types/gochina.ts`.
6. Add minimal mock data in `lib/mock-data.ts`.
7. Wire pages to mount components and mock data.
8. Run typecheck/build and confirm all routes render.

## 9. Acceptance Criteria

- All six required routes exist and render without errors.
- The app has one shared layout and navigation.
- Planner and Communication Card Assistant have clear feature mount points.
- Folder ownership is clear for both workstreams.
- Shared TypeScript types exist and are usable by both modules.
- Mock data exists locally and does not depend on external services.
- No real planner agent, LLM call, OCR, speech-to-text, Supabase, authentication, database, upload backend, or polished final UI is implemented.
```


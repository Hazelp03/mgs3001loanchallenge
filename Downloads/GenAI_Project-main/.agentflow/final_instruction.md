# Agentflow Reconciliation: GoChina App Shell

## Source Files Reviewed

- `.agentflow/plan.md`
- `.agentflow/claude_review.md`
- `.agentflow/gemini_ui_spec.md` (updated with Codex `impeccable` frontend guidance)
- `gochina-background.md`
- `2026-05-19-gochina-design.md`

## Decision Summary

The revised source of truth is `.agentflow/plan.md`.

Claude and Gemini both gave useful feedback, but some recommendations exceed the current App Shell scope. The current task is a Phase 0 shared skeleton, not the final product architecture.

The frontend source of truth for UI guidance is now `.agentflow/gemini_ui_spec.md`, which combines Gemini's review with Codex's `impeccable` product UI principles.

## Adopted Feedback

- Move shared types and mock data before feature mount components in the implementation order.
- Clarify that the App Structure team owns `app/` and wires feature components into routes.
- Define mount components as page-level feature entry components that receive mock data through props.
- Add minimal Next.js shell infrastructure: `loading.tsx`, `error.tsx`, and `not-found.tsx`.
- Add mobile-first navigation expectations while keeping desktop responsive.
- Add accessibility basics: semantic landmarks and 44px touch targets.
- Keep mock data minimal and prevent components from depending on multiple records or fixed mock IDs.
- Avoid global state and API calls in the App Shell stage.

## Partially Adopted Feedback

- Claude's concern about future trip-centric integration is valid for a later phase, but not for this shell task. The six required routes remain unchanged.
- Claude's API naming concern is noted, but no API route handlers will be created now. Endpoint names are documented placeholders only.
- Gemini's mobile-first recommendation is adopted, but the desktop view should not be forced into a `max-w-md` phone frame.
- Gemini's placeholder status idea is adopted only as a generic `"pending"` / `"mocked"` handoff status, not as OCR or feature workflow state.

## Rejected Feedback

- Do not replace the required flat routes with `/auth`, `/trip/new`, or `/trip/[id]`.
- Do not add authentication placeholders in this shell stage.
- Do not create `app/api/**/route.ts` files returning `501`.
- Do not rename the whole navigation layer to a bottom-only `BottomNav`.
- Do not drop `/dashboard` or `/toolkit` from navigation planning.
- Do not reduce the project to a mobile-only desktop preview.

## Implementation Instruction

When implementation begins, follow `.agentflow/plan.md` exactly.

Keep the build focused on the App Shell only:

- routes
- shared layout
- navigation
- feature mount points
- shared types
- local mock data
- minimal shell loading/error/not-found states

Do not implement feature logic, external services, authentication, database, upload backend, real API routes, or final polished UI.

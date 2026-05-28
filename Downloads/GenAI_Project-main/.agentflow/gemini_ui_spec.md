# GoChina App Shell Frontend Spec: Gemini + Impeccable Review

This file combines the external Gemini UI review with Codex's `impeccable` skill review.

The goal is to guide the App Shell frontend only. Do not expand this into final feature UI, authentication, database, OCR, speech-to-text, LLM calls, file uploads, or polished production visuals.

## 1. Frontend Verdict

The App Shell plan is directionally sound because it defines shared routes, feature mount points, and team ownership before either feature team starts building.

The main frontend risk is not visual polish. The risk is building a shell that feels desktop-first and later forces the Communication Card Assistant team to redesign for mobile travel use.

The shell should therefore be:

- mobile-first
- responsive on desktop
- visually restrained
- easy for two feature teams to plug into
- clear about placeholder status and ownership

Do not force the desktop view into a phone-sized `max-w-md` preview. Desktop should use available space responsibly while keeping the same information architecture.

## 2. Recommended Shell Layout

Use a simple shared `AppShell` around every route.

Recommended structure:

```text
AppShell
  Header
    Brand / current section title
    Optional small status or route context
  MainNav
    Mobile: bottom or sticky compact navigation
    Desktop: simple top/header navigation
  main
    Route content
```

Layout rules:

- Mobile styles are the base styles.
- Add desktop structure with `min-width` breakpoints.
- Use semantic landmarks: `<header>`, `<nav>`, `<main>`.
- Use one consistent shell across `/`, `/dashboard`, `/planner`, `/assistant`, `/cards`, and `/toolkit`.
- Keep route content left-aligned by default. Avoid centered-stack layouts for every page.
- Use cards only for genuinely distinct, actionable placeholders. Do not nest cards inside cards.

Desktop behavior:

- Do not use a hard mobile preview frame.
- Use a readable content width for prose-heavy pages.
- Let dashboard or placeholder overview sections use a wider responsive grid when useful.

Mobile behavior:

- Navigation must be reachable with one hand.
- Bottom navigation is acceptable for primary app routes, but the component may still be named `MainNav`.
- Respect safe areas if bottom navigation is fixed.
- Do not rely on hover for functionality.

## 3. Component Hierarchy Suggestions

The shell should use a small and predictable component set:

```text
components/layout/AppShell.tsx
components/layout/MainNav.tsx
components/shared/PlaceholderPanel.tsx

features/planner/PlannerMount.tsx
features/assistant/AssistantMount.tsx
features/cards/CardsMount.tsx
features/toolkit/ToolkitMount.tsx
```

`AppShell` should:

- own the high-level page structure
- render shared navigation
- provide consistent spacing and background
- avoid feature-specific logic

`MainNav` should:

- include all required routes
- show an active route state
- use accessible link text and focus states
- keep tap targets at least `44px`
- adapt between mobile and desktop without duplicating route definitions

`PlaceholderPanel` should:

- communicate the feature name
- show owner/workstream
- show a simple status such as `"pending"` or `"mocked"`
- accept a short description of the future mount point
- optionally accept one small mock preview item

Avoid turning `PlaceholderPanel` into a generic demo dashboard. It is a handoff artifact, not a fake product.

## 4. Visual Direction

Use the `impeccable` product-register guidance: design serves the task, so familiarity and consistency matter more than visual novelty.

Recommended design stance:

- Color strategy: restrained.
- Theme: light, because tourists are likely using the app outdoors, in transit, or in bright public spaces.
- Palette: warm cultural cues are fine, but use accent color sparingly.
- Typography: system UI or Inter-style sans; one family is enough.
- Type scale: fixed rem sizes, not viewport-scaled text.
- Motion: only state feedback, around 150-250ms, no decorative page-load choreography.

Avoid:

- gradient text
- glassmorphism
- decorative blobs or orbs
- heavy shadows
- side-stripe accent borders
- identical icon-card grids everywhere
- display fonts in labels, buttons, or data
- color used as decoration instead of state or hierarchy

## 5. Responsive And Accessibility Notes

Mobile-first requirements:

- Base layout should work cleanly at narrow widths first.
- Add desktop enhancements with `min-width` breakpoints.
- Touch targets should be at least `44px`.
- Fixed bottom navigation should account for `env(safe-area-inset-bottom)`.
- Do not rely on hover to reveal required actions.

Accessibility requirements:

- Use semantic landmarks.
- Provide visible focus states.
- Maintain readable contrast for text and navigation states.
- Keep route labels clear and not icon-only unless paired with accessible labels.
- Use skeleton or simple text placeholders for loading states, not centered spinners as the main pattern.
- Error placeholders should explain that the route failed to load and offer a safe way back to dashboard or home.

Content requirements:

- Placeholder copy should be short and operational.
- Avoid marketing-heavy language inside the app shell.
- Do not describe implementation details to end users.
- Handoff metadata such as owner/status can appear in placeholder panels during this skeleton phase.

## 6. What To Avoid

Avoid these scope mistakes:

- Do not create final Planner UI.
- Do not create real Assistant workflow screens.
- Do not add OCR upload UI beyond placeholder language.
- Do not add speech controls.
- Do not add auth or user profile UI.
- Do not create API route handlers.
- Do not introduce Redux or global app state.
- Do not build a fake backend through mock data.

Avoid these UI mistakes:

- Do not force desktop into a phone shell.
- Do not remove `/dashboard` or `/toolkit` from the shell.
- Do not rename navigation to `BottomNav` if it will also serve desktop layouts.
- Do not make every route an identical card grid.
- Do not add decorative animation or ornate cultural styling at shell stage.

## 7. Concrete Plan Edits For Codex

Apply these edits to the implementation plan:

1. Keep the six required routes unchanged: `/`, `/dashboard`, `/planner`, `/assistant`, `/cards`, `/toolkit`.
2. Add `loading.tsx`, `error.tsx`, and `not-found.tsx` to `app/`.
3. Keep `MainNav.tsx`, but specify mobile-first behavior with bottom or sticky navigation on small screens and header/top navigation on desktop.
4. Add `PlaceholderPanel` props for `featureName`, `owner`, `status`, `description`, and optional preview content.
5. Require semantic layout landmarks in `AppShell`.
6. Require `44px` minimum touch targets for navigation and shell controls.
7. Use restrained warm theme tokens in `globals.css`, but avoid final polish.
8. Keep mock data minimal and status-oriented, not workflow-complete.
9. Do not add real API route handlers or fake 501 endpoints in this shell stage.
10. Verify the shell at mobile and desktop widths after implementation.

## 8. Final UI Recommendation

Build a calm, utilitarian product shell with light warm neutrals, clear route navigation, and restrained red/gold accents only for active states or primary actions.

The shell should make the two future modules easy to find and easy to replace, not impressive on its own. The best version at this stage feels like a clean shared workspace for the team, with enough mobile discipline that the in-trip assistant will not need a layout rewrite later.


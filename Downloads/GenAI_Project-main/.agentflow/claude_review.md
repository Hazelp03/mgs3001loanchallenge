# Claude Code Review: GoChina Current Project

**Date:** 2026-05-20
**Branch:** `feature/app-shell`
**Reviewer:** Claude Code (external architecture/code reviewer)

---

## 1. Summary Verdict

The project passes typecheck, contract tests, and production build. The six-route structure from `.agentflow/plan.md` is intact, the feature mount pattern is correctly implemented, and the module boundary between the Planner team and the Communication Card Assistant team is clean. No real API routes, authentication, database, or backend logic has leaked into the shell.

**However**, the implementation has gone substantially beyond "minimal shared shell" into a richly styled "Travel Wallet" visual system (681 lines of CSS, layered card compositions, 7 animation keyframes, a custom design-token palette). This is a product-design-level investment that was not scoped in the Phase 0 shell plan. While the visual direction generally avoids the red-flag anti-references listed in PRODUCT.md (no dragons, lanterns, or brush fonts), it introduces a strong "archive/wallet" metaphor that is not grounded in PRODUCT.md's stated brand personality ("Pragmatic," "Reassuring," "Modern-Bridging"). The design also conflicts with PRODUCT.md on one specific point: the header uses `backdrop-blur-sm` (glassmorphism), which is explicitly listed as an anti-reference.

The most pressing issues are: (1) the glassmorphism in the header, (2) the dashboard route being hidden from navigation, (3) missing page-level metadata, and (4) the absence of component rendering tests or accessibility automation.

---

## 2. Blocking Issues

### B-1: Glassmorphism in sticky header conflicts with PRODUCT.md anti-reference

- **Severity:** Blocker
- **File:** [components/layout/AppShell.tsx:10](components/layout/AppShell.tsx#L10)
- **Problem:** The `<header>` uses `bg-wallet-paper/95 backdrop-blur-sm`. PRODUCT.md line 42 explicitly lists "glassmorphism" as an anti-reference: "Avoid AI SaaS cliches: No gradient text, glassmorphism, decorative blobs, vague productivity claims, or oversized marketing cards inside the product shell."
- **Why it matters:** This is a direct product-policy violation. If the product direction bans glassmorphism, the shell must comply.
- **Recommendation:** Replace `bg-wallet-paper/95 backdrop-blur-sm` with opaque `bg-wallet-paper`. A solid header background with the existing `border-b border-shell-border` is sufficient for the "pragmatic" brand personality.

### B-2: Dashboard route hidden from primary navigation

- **Severity:** Blocker
- **File:** [components/layout/MainNav.tsx:8](components/layout/MainNav.tsx#L8)
- **Problem:** The `/dashboard` route has `visible: false` in the `routes` array. The plan.md states `/dashboard` is a "Placeholder hub for trips, planner entry, and assistant entry." Hiding the primary hub from navigation means users can only reach it by knowing the URL or from the homepage card link labeled "Trip info." The mobile bottom nav has 5 columns (`grid-cols-5`) with only 5 visible items, so hiding one item doesn't reduce column count — it just wastes a slot.
- **Why it matters:** The dashboard is defined in the plan as a core route. If it's intentionally hidden, the plan needs updating. If it's not intentional, users lose access to the trip hub.
- **Recommendation:** Either set `visible: true` for the `/dashboard` route, or update `.agentflow/plan.md` to reflect the intentional exclusion and explain the rationale.

---

## 3. High Priority Issues

### H-1: No page-level metadata exports on route pages

- **Severity:** High
- **File:** [app/planner/page.tsx](app/planner/page.tsx), [app/assistant/page.tsx](app/assistant/page.tsx), [app/cards/page.tsx](app/cards/page.tsx), [app/toolkit/page.tsx](app/toolkit/page.tsx), [app/dashboard/page.tsx](app/dashboard/page.tsx)
- **Problem:** Only the root `layout.tsx` exports `metadata` (with title "GoChina"). None of the six route pages export their own `metadata` for page-specific titles or descriptions. Every page will read "GoChina" in browser tabs and search results.
- **Why it matters:** WCAG 2.4.2 (Page Titled) requires descriptive page titles. This also blocks teams from shipping SEO-friendly pages.
- **Recommendation:** Add `export const metadata: Metadata` to each `page.tsx` with a descriptive title (e.g., "Travel Planner — GoChina", "Communication Assistant — GoChina", "Saved Cards — GoChina").

### H-2: "Archival" metaphor is not grounded in PRODUCT.md

- **Severity:** High
- **File:** Multiple files (app/page.tsx, features/planner/PlannerMount.tsx, features/toolkit/ToolkitMount.tsx, components/layout/AppShell.tsx)
- **Problem:** The user-facing copy uses an "archive" / "archival" / "physical-style digital wallet" framing extensively: "Archive toolkit" ([app/page.tsx:96](app/page.tsx#L96)), "archival insights" ([PlannerMount.tsx:54](features/planner/PlannerMount.tsx#L54)), "Archival Tools" ([ToolkitMount.tsx:15](features/toolkit/ToolkitMount.tsx#L15)), "Archival Guidelines" ([AppShell.tsx:69](components/layout/AppShell.tsx#L69) footer link), "GoChina Travel Archive" ([AppShell.tsx:73](components/layout/AppShell.tsx#L73) footer). PRODUCT.md describes the brand as "Pragmatic," "Reassuring," and "Modern-Bridging" — not "archival." The archive/wallet metaphor may be a valid design direction, but it was not established in the product brief or the shell plan, and it risks confusing the product's identity.
- **Why it matters:** The two feature teams will build on top of this language. If "archive" is not the approved product voice, both teams will need to rewrite copy later. If it IS the approved direction, PRODUCT.md needs updating.
- **Recommendation:** Decide whether "archive/wallet" is the approved product metaphor. If yes, update PRODUCT.md to reflect it. If no, rewrite copy to use the approved language before teams start building features.

### H-3: Missing component rendering tests

- **Severity:** High
- **File:** tests/ (no React component tests exist)
- **Problem:** The two contract test files only verify file existence, string matching, and CSS token presence. No tests verify that components render without errors, that props are consumed correctly, or that interactive elements meet accessibility requirements. The plan's acceptance criteria include "manually confirm all six routes render" — but there is no automated equivalent.
- **Why it matters:** Without component rendering tests, teams working in parallel cannot validate that their mount components continue to work after changes to shared infrastructure (AppShell, types, mock data). A regression in AppShell could silently break all feature mounts.
- **Recommendation:** Add at minimum a set of smoke tests using React Testing Library that: renders each `page.tsx` and asserts the output contains expected landmarks/headings; renders each feature mount component with mock data and asserts no throw; renders MainNav and asserts `aria-current="page"` is applied correctly.

### H-4: No automated accessibility checks

- **Severity:** High
- **File:** No axe-core or equivalent in the project
- **Problem:** PRODUCT.md requires WCAG AA as the baseline. The code uses semantic landmarks and focus-visible styles, but there are no automated checks to verify contrast ratios, heading hierarchy, or ARIA correctness. The extensive use of `text-wallet-muted` (which maps to `--wallet-muted: 47% 0.016 68`) on a `--notebook-paper` (99.1% 0.004 86) background may not meet the 4.5:1 contrast ratio for normal text.
- **Why it matters:** WCAG AA compliance cannot be claimed without verification. Teams adding features will introduce accessibility regressions without guardrails.
- **Recommendation:** Integrate `@axe-core/playwright` or `jest-axe` into the test suite. Run accessibility audits on each route page. Verify the `--wallet-muted` / `--notebook-paper` contrast ratio specifically.

### H-5: Hardcoded `en` lang on `<html>` with no direction for multilingual content

- **Severity:** High
- **File:** [app/layout.tsx:17](app/layout.tsx#L17)
- **Problem:** `<html lang="en">` is hardcoded. The app will display Chinese text, pinyin, and English simultaneously (see AssistantMount.tsx card phrases). PRODUCT.md says: "Chinese, English, and pinyin should be visually distinguishable without depending only on color." The `lang="en"` attribute tells screen readers to use English pronunciation rules for all content, including Chinese text, which will produce incorrect readings.
- **Why it matters:** This is both an accessibility issue (WCAG 3.1.1 Language of Page) and a practical usability problem for screen reader users who will encounter Chinese and pinyin text throughout the assistant and cards features.
- **Recommendation:** Either set `lang="en"` and wrap Chinese/pinyin text in `<span lang="zh">` elements, or use a more nuanced approach to language markup. At minimum, the mixed-language content in AssistantMount and CardsMount needs per-element language attributes.

---

## 4. Medium / Low Priority Issues

### M-1: Hardcoded `min-h-[calc(100vh-188px)]` in AppShell main region

- **Severity:** Medium
- **File:** [components/layout/AppShell.tsx:49](components/layout/AppShell.tsx#L49)
- **Problem:** The `<main>` region uses `min-h-[calc(100vh-188px)]`. This 188px value accounts for the header, mobile bottom nav, and footer. If any of these heights change, the calc breaks. The mobile nav also adds `pb-28` and footer adds `pb-24 md:pb-0`, creating fragile coordination between three files.
- **Why it matters:** A small padding change in the header could break the layout across all routes. This is especially risky when two teams are working independently.
- **Recommendation:** Replace the hardcoded value with CSS that doesn't depend on a magic number — for example, use flexbox column layout with `flex-1` on the main region, or use CSS Grid with `grid-template-rows`.

### M-2: `overflow-x: clip` on body can hide content at narrow widths

- **Severity:** Medium
- **File:** [app/globals.css:49](app/globals.css#L49)
- **Problem:** `overflow-x: clip` on `<body>` prevents horizontal scrolling entirely. On very narrow viewports (sub-320px), content that overflows will be clipped rather than scrollable. The wallet-stage uses absolute positioning with specific widths that could overflow on small screens. `clip` is more aggressive than `hidden` — it also prevents programmatic scrolling.
- **Why it matters:** Mobile-first design should accommodate the narrowest real-device viewports.
- **Recommendation:** Change to `overflow-x: hidden` or confine `clip` to specific container elements (like `.wallet-stage` which already has `overflow: hidden` on mobile). Alternatively, ensure all content fits within 280px minimum width.

### M-3: PlannerMount displays misleading duration

- **Severity:** Medium
- **File:** [features/planner/PlannerMount.tsx:30](features/planner/PlannerMount.tsx#L30)
- **Problem:** The duration field displays `${itineraryDay.items.length + 2} days`. The mock data has 2 items, so it shows "4 days" — but the mock trip preference shows "2026-06-10 to 2026-06-13" which is 4 days independently. The formula `items.length + 2` is a coincidence for this specific mock data, not a real calculation. When a team adds real data with a different number of items, this will show wrong values.
- **Why it matters:** This creates a false data dependency. A team member unfamiliar with the mock data assumptions could propagate this pattern into real implementation.
- **Recommendation:** Either pass the duration explicitly as a prop, or compute it from `startDate`/`endDate` using a date utility. Do not derive trip duration from the count of itinerary items.

### M-4: `sampleSavedCard` created via spread of `sampleCommunicationCard`

- **Severity:** Low
- **File:** [lib/mock-data.ts:64-68](lib/mock-data.ts#L64-L68)
- **Problem:** `sampleSavedCard` is defined as `{...sampleCommunicationCard, id: "sample-saved-card-1", saved: true}`. If a field is added to `CommunicationCard`, it's inherited automatically. If a field is removed, it causes a type error only at the spread site. This is subtle and fragile.
- **Why it matters:** Low risk currently, but the pattern obscures intent. A future refactor of `CommunicationCard` could silently change the shape of `sampleSavedCard`.
- **Recommendation:** Define `sampleSavedCard` as a standalone object literal, or add a factory function `makeSavedCard(card: CommunicationCard): CommunicationCard`.

### M-5: Footer links are dead anchors pointing to `#`

- **Severity:** Low
- **File:** [components/layout/AppShell.tsx:62-69](components/layout/AppShell.tsx#L62-L69)
- **Problem:** All three footer links (`Terms of Service`, `Privacy Policy`, `Archival Guidelines`) point to `href="#"`. They look like real navigation but go nowhere. This also fails WCAG 2.1.1 (keyboard accessibility on non-functional anchors).
- **Why it matters:** Low for an MVP shell, but dead links erode trust. If these are intentionally placeholder links for the shell stage, they should be visually distinct from functional links.
- **Recommendation:** Either remove the footer links until real pages exist, or render them as plain `<span>` elements (not `<a>`) if they are intentionally non-functional in the shell stage.

### M-6: `data-design-surface="travel-wallet"` attribute with no visible consumer

- **Severity:** Low
- **File:** [app/page.tsx:5](app/page.tsx#L5)
- **Problem:** The `<section>` carries a `data-design-surface` attribute. This custom data attribute has no CSS or JS consumer visible in the codebase. If it's a convention marker for the visual direction, its purpose is unclear.
- **Why it matters:** Teams may copy this pattern without understanding its purpose, leading to inconsistent markup.
- **Recommendation:** Document the convention in PRODUCT.md or remove the attribute if it has no functional purpose.

---

## 5. Missing Tests Or Verification

| Gap | Risk |
|-----|------|
| **Component rendering tests** (React Testing Library) | No automated check that components render with mock data. Regressions in AppShell or mock data shape break feature mounts silently. |
| **Accessibility audits** (axe-core / jest-axe) | WCAG AA compliance is claimed in PRODUCT.md but never verified. Contrast ratios for muted text, focus order, and heading hierarchy are unchecked. |
| **Route render integration test** | Plan.md acceptance criteria: "manually confirm all six routes render." This should be automated with a Playwright or Cypress smoke test. |
| **Touch-target contract test for all interactive elements** | The existing test only checks MainNav for `min-h-[44px]`. Buttons in PlannerMount, AssistantMount, CardsMount, AppShell, and the homepage are not verified. |
| **MainNav `visible: false` test** | No test confirms that the dashboard route's visibility state is intentional. A contract test asserting the exact set of visible routes would catch unintended changes. |
| **Mobile layout visual testing** | The wallet-stage uses absolute positioning with specific pixel values. No test verifies these don't overlap or clip at 320px, 375px, or 390px viewport widths. |
| **Type exhaustiveness checks** | `ShellStatus` has three values (`"available"`, `"saved"`, `"guide"`) but the mock data and components only use `"available"`. No test ensures all status values are handled by UI. |

---

## 6. Recommended Codex Action Plan

**Phase A — Fix Blockers (before any feature work starts):**

1. Remove `backdrop-blur-sm` from AppShell header. Use solid `bg-wallet-paper`.
2. Set dashboard route to `visible: true` in MainNav, OR update plan.md to explain the intentional hidden state.

**Phase B — Fix High Priority (before teams build real features):**

3. Add `export const metadata` to all six route pages.
4. Resolve the "archive/wallet" metaphor decision with product stakeholders. Update PRODUCT.md or rewrite copy accordingly.
5. Add a minimal component rendering test suite (React Testing Library + jest-axe).
6. Run axe-core against each route and fix any contrast or landmark violations.
7. Add `lang="zh"` spans around Chinese text in AssistantMount and CardsMount.

**Phase C — Medium Priority (before merge to main):**

8. Replace the hardcoded `188px` calc in AppShell with a flex-based layout.
9. Change `overflow-x: clip` on body to `overflow-x: hidden`, or confine `clip` to the wallet-stage container.
10. Fix the duration display in PlannerMount to not derive from `items.length + 2`.
11. Define `sampleSavedCard` as a standalone object or factory function.

**Phase D — Low Priority (can ship without, but track):**

12. Replace dead footer anchor links with `<span>` elements or remove them.
13. Document or remove the `data-design-surface` attribute.
14. Add contract tests for touch targets on all interactive elements, not just MainNav.

---

## 7. Commands Run

| Command | Result |
|---------|--------|
| `npm run typecheck` | Passed (no errors) |
| `npm test` | Passed (both test suites) |
| `npm run build` | Passed (all 7 routes generated as static pages, 106 kB first-load JS) |

import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";

const root = process.cwd();

function file(pathname) {
  return path.join(root, pathname);
}

function read(pathname) {
  return readFileSync(file(pathname), "utf8");
}

function assertExists(pathname) {
  assert.ok(existsSync(file(pathname)), `${pathname} should exist`);
}

const requiredFiles = [
  "app/globals.css",
  "app/layout.tsx",
  "app/loading.tsx",
  "app/error.tsx",
  "app/not-found.tsx",
  "app/page.tsx",
  "app/dashboard/page.tsx",
  "app/planner/page.tsx",
  "app/assistant/page.tsx",
  "app/cards/page.tsx",
  "app/toolkit/page.tsx",
  "components/layout/AppShell.tsx",
  "components/layout/MainNav.tsx",
  "components/shared/PlaceholderPanel.tsx",
  "features/planner/PlannerMount.tsx",
  "features/assistant/AssistantMount.tsx",
  "features/cards/CardsMount.tsx",
  "features/toolkit/ToolkitMount.tsx",
  "types/gochina.ts",
  "lib/mock-data.ts",
];

for (const pathname of requiredFiles) {
  assertExists(pathname);
}

assert.ok(!existsSync(file("app/api")), "App Shell stage should not create app/api routes");

const nav = read("components/layout/MainNav.tsx");
for (const route of ["/", "/dashboard", "/planner", "/assistant", "/cards", "/toolkit"]) {
  assert.match(nav, new RegExp(`href: ["']${route}["']`), `MainNav route config should include ${route}`);
}
assert.match(nav, /min-h-\[44px\]|h-11|py-3/, "MainNav should provide 44px touch targets");

const appShell = read("components/layout/AppShell.tsx");
assert.match(appShell, /<header\b/, "AppShell should render a semantic header");
assert.match(appShell, /<main\b/, "AppShell should render a semantic main region");
assert.match(appShell, /<MainNav\b/, "AppShell should render MainNav");

const placeholder = read("components/shared/PlaceholderPanel.tsx");
for (const prop of ["featureName", "owner", "status", "description"]) {
  assert.match(placeholder, new RegExp(`${prop}[?:]`), `PlaceholderPanel props should include ${prop}`);
}

const types = read("types/gochina.ts");
for (const typeName of [
  "TripPreference",
  "ItineraryDay",
  "ItineraryItem",
  "AssistantScenario",
  "AssistantInputType",
  "TranslationItem",
  "SelectedElement",
  "CommunicationCard",
  "AssistantSessionSummary",
  "ToolkitArticle",
]) {
  assert.match(types, new RegExp(`export (type|interface) ${typeName}\\b`), `types/gochina.ts should export ${typeName}`);
}

const mocks = read("lib/mock-data.ts");
for (const exportName of [
  "sampleItineraryDay",
  "sampleTranslationItem",
  "sampleCommunicationCard",
  "sampleSavedCard",
  "sampleToolkitArticles",
]) {
  assert.match(mocks, new RegExp(`export const ${exportName}\\b`), `mock-data.ts should export ${exportName}`);
}

const userFacingFiles = [
  "app/page.tsx",
  "app/dashboard/page.tsx",
  "components/layout/AppShell.tsx",
  "components/shared/PlaceholderPanel.tsx",
  "features/planner/PlannerMount.tsx",
  "features/assistant/AssistantMount.tsx",
  "features/cards/CardsMount.tsx",
  "features/toolkit/ToolkitMount.tsx",
];

const bannedUserFacingTerms = [
  "Phase 0",
  "App Shell",
  "mount point",
  "mocked",
  "pending",
  "placeholder",
  "workstream",
];

for (const pathname of userFacingFiles) {
  const source = read(pathname);
  for (const term of bannedUserFacingTerms) {
    assert.ok(
      !source.includes(term),
      `${pathname} should not expose internal handoff term "${term}" in user-facing copy`,
    );
  }
}

console.log("App Shell contract checks passed.");

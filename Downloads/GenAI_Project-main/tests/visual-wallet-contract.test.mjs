import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";

const root = process.cwd();

function read(pathname) {
  return readFileSync(path.join(root, pathname), "utf8");
}

const css = read("app/globals.css");

for (const token of [
  "--wallet-paper",
  "--wallet-ticket",
  "--wallet-clay",
  "--wallet-receipt",
  "--wallet-ink",
  "--notebook-paper",
  "--notebook-grid",
  "--motion-ease-out",
]) {
  assert.match(css, new RegExp(`${token}:`), `globals.css should define ${token}`);
}

for (const className of [
  ".notebook-ground",
  ".paper-panel",
  ".travel-wallet-hero",
  ".motion-rise",
  ".delight-stamp",
  ".ticket-glint",
  ".wallet-pass",
  ".wallet-receipt",
  ".mono-label",
]) {
  assert.match(css, new RegExp(className.replace(".", "\\.")), `globals.css should define ${className}`);
}

assert.match(
  css,
  /@media \(prefers-reduced-motion: reduce\)/,
  "globals.css should respect reduced motion preferences",
);

const homePage = read("app/page.tsx");
assert.match(
  homePage,
  /data-design-surface="travel-wallet"/,
  "Home page should expose the approved Travel Wallet visual surface",
);
assert.match(
  homePage,
  /travel-wallet-hero/,
  "Home page should render the Travel Wallet hero composition",
);
assert.match(
  homePage,
  /notebook-ground/,
  "Home page should opt into the notebook-style lighter background treatment",
);
assert.match(
  homePage,
  /delight-stamp/,
  "Home page should include one memorable Travel Wallet delight detail",
);

const nav = read("components/layout/MainNav.tsx");
for (const route of ["/", "/dashboard", "/planner", "/assistant", "/cards", "/toolkit"]) {
  assert.match(nav, new RegExp(`href: ["']${route}["']`), `Navigation route ${route} should remain intact`);
}

console.log("Travel Wallet visual contract checks passed.");

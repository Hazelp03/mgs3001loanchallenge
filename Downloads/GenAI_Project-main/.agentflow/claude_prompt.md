# Claude Code Review Prompt: GoChina Current Project

You are Claude Code acting as an external architecture and code reviewer for the current GoChina repository.

Do not implement fixes. Do not refactor. Do not edit product code. Your job is to inspect the current project and return practical review feedback for Codex to act on later.

If you are running inside Claude Code with filesystem access, write your final review to:

```text
.agentflow/claude_review.md
```

If you cannot write files, return the same Markdown review in chat so it can be saved manually.

## Project Context

GoChina is a GenAI course MVP for international visitors traveling in China, especially first-time or low-experience European tourists aged around 20-40.

The MVP has two core product features:

1. AI Travel Planner
2. Communication Card Assistant

The app shell is infrastructure, not a third product feature. It should help the two product modules feel connected while letting separate teams work independently.

Important product/design boundaries:

- Avoid making the shell a generic chatbot wrapper.
- Avoid super-app density and overloaded navigation.
- Avoid orientalist visual cliches such as dragons, lanterns, brush fonts, cloud motifs, or decorative calligraphy.
- Avoid AI SaaS cliches such as vague productivity claims, glassmorphism, decorative blobs, or gradient text.
- Keep workflows pragmatic, reassuring, task-oriented, accessible, and mobile-friendly.
- Target WCAG AA, semantic landmarks, keyboard access, clear focus states, and strong glance readability.

## Review Target

Review the current repository state, including uncommitted changes in the working tree.

Useful starting files:

```text
.agentflow/plan.md
PRODUCT.md
README.md
package.json
app/
components/
features/
lib/
types/
tests/
tailwind.config.ts
```

At the time this prompt was generated, the project is a Next.js App Router + TypeScript + Tailwind app. The package scripts are:

```text
npm run typecheck
npm run build
npm test
```

Please inspect the real files rather than relying only on this prompt. Start with:

```bash
git status --short
git diff --stat
git diff
```

Then read the relevant source files and tests.

## Specific Questions To Answer

Please review for:

- Architecture risks and module boundary problems.
- Whether the implementation still matches the App Shell scope in `.agentflow/plan.md`.
- Whether any user-facing copy leaks internal handoff language or over-promises future functionality.
- Whether the current visual direction conflicts with `PRODUCT.md` or accessibility requirements.
- Mobile navigation, layout resilience, touch target, and text-overflow risks.
- Next.js App Router correctness, client/server component boundaries, metadata, routing, and semantic landmarks.
- TypeScript type quality and whether shared types are minimal but useful.
- Mock data risks, including accidental fake-backend behavior or misleading product state.
- Missing tests or weak contract tests.
- Build, typecheck, and runtime risks.
- Any issue that could block two teams from safely building planner and assistant modules in parallel.

## Verification

If available in your environment, run:

```bash
npm run typecheck
npm test
npm run build
```

If a command fails, include:

- the command
- the key failure output
- your interpretation
- whether the failure is likely caused by the current code, dependencies, environment, or test assumptions

Do not install dependencies unless they are already present or the user explicitly approves that in your environment.

## Output Format

Write the review in Markdown with these sections:

1. Summary Verdict
2. Blocking Issues
3. High Priority Issues
4. Medium / Low Priority Issues
5. Missing Tests Or Verification
6. Recommended Codex Action Plan
7. Commands Run

For each issue, include:

- severity: Blocker, High, Medium, or Low
- file and line reference when possible
- the problem
- why it matters
- the exact change you recommend

Keep the review direct and actionable. Prefer concrete file-level feedback over broad commentary. Do not provide implementation patches.

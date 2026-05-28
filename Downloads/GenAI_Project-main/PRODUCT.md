# Product

## Register

product

## Users

GoChina is for international visitors traveling in China, especially first-time or low-experience European tourists aged around 20-40.

Users may be planning before departure, navigating unfamiliar city situations, reading signs or menus, or trying to communicate with local people during the trip. They may feel time pressure, language uncertainty, and travel anxiety caused by a large information gap.

The primary workflow is task-oriented: plan a trip before arrival, understand real-world Chinese text or speech during the trip, and produce clear bilingual communication cards that can be shown directly to local people.

## Product Purpose

GoChina is an AI-powered travel assistant that connects two core product features inside one shared app experience:

- AI Travel Planner for structured pre-trip itinerary planning.
- Communication Card Assistant for in-trip translation, explanation, and bilingual card generation.

The product exists to reduce uncertainty for travelers in China. Success means users can move from planning to real-world communication with less cognitive load, fewer misunderstandings, and clearer next actions.

The app shell is infrastructure, not a third product feature. It should make the two core modules easy to find, easy to understand, and easy for separate teams to build inside.

## Brand Personality

Pragmatic: The product should feel useful, direct, and action-oriented. It should favor clear task flows over decorative experiences.

Reassuring: Travel anxiety comes from uncertainty and information gaps. Visual rhythm, feedback states, loading states, and copy should provide strong certainty and lower cognitive load.

Modern-Bridging: GoChina is a bridge between languages, contexts, and everyday life patterns. Its tone should be objective, clear, and modern rather than exoticized or overly casual.

## Anti-references

Not a super-app clone: Do not imitate Dianping, Meituan, or other dense local-life super-app structures. Avoid deep category trees, review feeds, overloaded homepages, and recommendation-heavy screens. Entry points should stay minimal.

No orientalist cliches: Avoid red lanterns, dragons, cloud motifs, brush fonts, decorative calligraphy, and other stereotyped visual shorthand for China.

Not a pure chat wrapper: The product should not feel like a generic chatbot with travel prompts. AI should support structured planner and assistant workflows, not replace the whole interface with a conversation box.

Avoid AI SaaS cliches: No gradient text, glassmorphism, decorative blobs, vague productivity claims, or oversized marketing cards inside the product shell.

## Design Principles

Start from the traveler’s next action: Every screen should make the next useful step obvious, especially when the user is in an unfamiliar public setting.

Reduce uncertainty visibly: Loading, processing, empty, error, and result states should explain what is happening and what the user can do next.

Keep entry points minimal: The app should expose only the major destinations users need, then let feature modules own their internal complexity.

Bridge without exoticizing: Use modern product patterns and restrained cultural warmth, not decorative stereotypes.

Structure AI output: Planner results, translations, explanations, and cards should be presented as readable artifacts with clear labels and review affordances.

## Accessibility & Inclusion

Target WCAG AA as the baseline for contrast, focus states, semantic landmarks, and keyboard accessibility.

Prioritize extreme glance readability. Communication cards and critical travel information should be readable quickly, at arm’s length, and under stress.

Design for one-handed mobile use. Primary actions and navigation should use large touch targets, avoid crowded controls, and reduce accidental taps.

Support offline resilience as a product direction. Even if full offline mode is not part of the current shell, future designs should account for saved cards, degraded connectivity, and clear messaging when network-dependent actions are unavailable.

Use clear multilingual presentation. Chinese, English, and pinyin should be visually distinguishable without depending only on color.

Avoid motion or interaction patterns that create hesitation. Motion should communicate state changes only, and reduced-motion users should still understand progress and outcomes.


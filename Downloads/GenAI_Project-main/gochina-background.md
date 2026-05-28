# GoChina Project Handoff Background

## 1. Project Overview

GoChina is a GenAI course MVP project.

The product is an AI-powered travel assistant for international visitors traveling in China, especially first-time or low-experience European tourists aged around 20–40.

The MVP has **two core product features only**:

1. **AI Travel Planner**
2. **Communication Card Assistant**

Important clarification:

- **App Structure + UI is not a third product feature.**
- App Structure + UI is a development responsibility assigned to the Planner-side team.
- Toolkit is only a secondary support UI section, not a core feature.
- The current immediate goal is to create an **App Shell / project skeleton**, not the final feature implementation.

The App Shell should allow different team members to later plug their feature modules into one shared app.

---

## 2. Final Product Logic

The MVP should be understood as:

```text
GoChina MVP
├── Feature 1: AI Travel Planner
└── Feature 2: Communication Card Assistant
```

### Feature 1: AI Travel Planner

The Planner helps users **before the trip**.

Users enter travel preferences, and the app generates a structured itinerary.

### Feature 2: Communication Card Assistant

The Communication Card Assistant helps users **during the trip**.

Users provide real-world input through image/OCR, voice, or text. The app translates or explains the input and generates a bilingual communication card that can be shown directly to local people.

---

## 3. Final Team Split

The team will be divided into two workstreams.

### Workstream 1: Planner + App Structure + UI

Team size: **4 people**

This workstream handles:

- Main app shell
- Routing
- Basic page structure
- Landing page placeholder
- Dashboard placeholder
- Shared layout components
- Shared app-level UI structure
- Planner page
- Trip preference form later
- Itinerary display later
- Planner agent integration later
- Future app-level integration

Important:

**App Structure + UI belongs to this workstream only as a development responsibility. It is not an independent product feature.**

### Workstream 2: Communication Card Assistant

Team size: **2 people**

This workstream handles:

- Communication Card Assistant page
- Image / OCR input later
- Voice input later
- Text input later
- Translation result later
- Communication card output later
- Save card UI later
- Summary UI later
- Toolkit UI if needed

This workstream is more focused because OCR, translation, speech-to-text, and card generation can rely on external LLM / OCR / speech APIs later.

---

## 4. Correct Development Model

The team should not build multiple separate MVPs.

Correct model:

```text
One shared GoChina App Shell
├── Planner module plugs into the shell
└── Communication Card Assistant module plugs into the shell
```

Wrong model:

```text
Separate Planner MVP + separate Card MVP
→ merge everything at the end
```

The App Shell should create common routes, layout, folder structure, mount points, and shared types so both workstreams can develop in parallel.

---

## 5. Current Immediate Goal

The immediate goal is **not** to build the full product.

The immediate goal is to plan and then create a minimal but clean App Shell.

The App Shell should provide:

- Route structure
- Layout structure
- Feature mount points
- Shared types
- Minimal mock placeholders
- Clear folder ownership
- Future API integration points

The App Shell should be simple. Do not polish the final frontend UI too early, because the UI should be adjusted after the two core features become clearer.

---

## 6. AI Travel Planner Requirements

The Travel Planner will later use a planner agent.

For now, the App Shell only needs a placeholder route and mount point for this feature.

### Future User Inputs

- City
- Start date
- End date
- Budget
- Travel pace
- Interests
- Dietary needs
- Allergies
- Hotel location
- Must-see places

### Future Output

The planner should eventually output:

- Day-by-day itinerary
- Time blocks
- Place names
- Activity types
- Meal suggestions
- Basic transport notes
- Short explanations
- Optional context or safety notes

### Future API Integration Point

```text
POST /api/planner/generate
```

For App Shell stage:

- Do not implement the real planner agent.
- Do not implement final planner UI.
- Only create route, placeholder, shared types, and clear mount point.

---

## 7. Communication Card Assistant Requirements

The Communication Card Assistant is the second core feature.

It should eventually support three input methods:

1. **Image / OCR input**
   - For menus, road signs, notices, screenshots, and other Chinese text.

2. **Voice input**
   - User speaks a request.
   - Later this will become speech-to-text.

3. **Text input**
   - Fallback input method.

### Future Main Workflow

```text
Input
→ Translation / Explanation
→ Select Elements
→ Communication Card
→ Summary
```

Important:

**Do not design Translate, Cards, and Summary as independent product modules. They are one continuous assistant workflow.**

### Future Scenarios

- Restaurant
- Daily sign / notice
- Taxi
- Hotel
- Custom

### Future Card Output

A Communication Card should eventually include:

- Large Chinese text
- English back-translation
- Pinyin
- Usage tip
- Scenario label
- Save button

The card should be readable enough to show directly to a local person.

### Future API Integration Points

```text
POST /api/assistant/image
POST /api/assistant/text
POST /api/assistant/card
POST /api/assistant/summary
```

For App Shell stage:

- Do not implement real OCR.
- Do not implement real voice input.
- Do not implement real LLM card generation.
- Only create route, placeholder, shared types, and clear mount point.

---

## 8. Toolkit

Toolkit is a secondary support UI section.

It may eventually include static guide cards such as:

- Payment
- Transport
- Restaurant etiquette
- Emergency
- Common phrases

For App Shell stage:

- Toolkit only needs a placeholder route.
- Do not spend too much time on visual design now.
- Final UI polish can happen after the two core features are clearer.

---

## 9. Recommended App Routes

The App Shell should support these routes:

```text
/             Landing placeholder
/dashboard    Dashboard placeholder
/planner      AI Travel Planner mount point
/assistant    Communication Card Assistant mount point
/cards        Saved Cards placeholder
/toolkit      Toolkit placeholder
```

Auth is not needed at App Shell stage.

Do not build real login or user profiles now.

---

## 10. Recommended Tech Stack

Use:

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui-style components if already available
- Local mock data
- Local React state only when necessary

Do not use real external services yet.

No real:

- LLM API
- OCR API
- Speech-to-text API
- Supabase Auth
- Supabase Database
- File upload backend

---

## 11. Suggested Folder Structure

```text
app/
  page.tsx
  dashboard/page.tsx
  planner/page.tsx
  assistant/page.tsx
  cards/page.tsx
  toolkit/page.tsx

components/
  layout/
  shared/

features/
  planner/
  assistant/
  cards/
  toolkit/

types/
  gochina.ts

lib/
  mock-data.ts
```

Suggested ownership:

```text
Planner + App Structure + UI team:
- app/
- components/layout/
- components/shared/
- features/planner/
- shared app structure

Communication Card Assistant team:
- features/assistant/
- features/cards/
- features/toolkit/ if needed
```

Shared files such as `types/gochina.ts` should be changed carefully because both teams may depend on them.

---

## 12. Key Types Needed Later

Define shared TypeScript types for future development:

- TripPreference
- ItineraryDay
- ItineraryItem
- AssistantScenario
- AssistantInputType
- TranslationItem
- SelectedElement
- CommunicationCard
- AssistantSessionSummary
- ToolkitArticle

At App Shell stage, these types can be simple. They only need to prepare future integration.

---

## 13. Minimal Mock Data Needed

Mock data can be minimal at App Shell stage.

Possible mock data:

- sample itinerary
- sample translation item
- sample communication card
- sample saved card
- sample toolkit article

Example Communication Card:

```text
Chinese:
我对花生过敏。请问这道菜里面有花生、花生酱或花生油吗？

English:
I am allergic to peanuts. Does this dish contain peanuts, peanut sauce, or peanut oil?

Pinyin:
Wǒ duì huāshēng guòmǐn...

Usage tip:
Show this card to restaurant staff before ordering.
```

---

## 14. Visual Design Direction

The final UI can use a warm cultural direction:

- Cream background
- Deep red accent
- Warm gold details
- Charcoal text
- White cards
- Rounded corners
- Soft shadows
- Mobile responsive layout

However, for the current App Shell planning stage:

- Do not over-focus on final visual design.
- Do not polish full frontend UI yet.
- Keep the shell clean and simple.
- Final UI can be adjusted after Planner and Communication Card features are clearer.

---

## 15. Safety and Warning Requirements Later

Future final MVP should consider:

- OCR may be wrong.
- Voice transcript may be wrong.
- LLM may hallucinate.
- Allergy risks may be uncertain.
- The app should not appear overconfident.

Possible warning text:

```text
Please confirm with local staff if unsure.
```

For App Shell stage:

- Only reserve places for future warnings.
- Do not implement final safety logic yet.

---

## 16. Mid-term Purpose

The App Shell should help the team show project progress during mid-term.

It should support explanation of:

- Project vision
- Two core features
- Team split
- App architecture
- Future integration plan
- Current progress

The App Shell does not need to be final UI or a fully functional product yet.

---

## 17. What Codex Should Do Next

Codex should first create an implementation plan for the App Shell.

Codex should not write code until the plan is reviewed.

The plan should be practical and short enough for the team to execute.

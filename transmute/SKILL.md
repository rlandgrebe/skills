---
name: transmute
description: Read-only clean-room deconstruction and first-principles redesign brief for migrating legacy features or applications into a target stack. Extracts the implementation-free behavioral core, triages what to modernize, drop, or replace from scratch, and proposes a target-idiomatic redesign before `align`. Use when rebuilding or migrating legacy pages, modules, or whole apps into a new stack without porting legacy constructs or losing hidden domain rules.
---

Deconstruct legacy code for a clean-room rebuild into a target stack: extract the real domain behavior free of legacy implementation baggage, triage what to modernize, drop, or replace from scratch, and propose a first-principles redesign grounded in the target stack. Your only job here is read-only analysis and briefing — do not edit project files, switch branches, write brief files to the repo, start an alignment dialogue, or implement anything unless the user explicitly asks in a follow-up.

**Orient across source, target, and explicit boundaries.**
- Identify the legacy source (a page, module, subsystem, or whole application) and the target (an existing codebase, a multi-target split such as API + new frontend, or a described greenfield stack). If either is genuinely ambiguous, ask one brief clarifying question before diving in.
- Honor upfront user boundaries immediately: if the user designates areas as out of scope, to be dropped, or to be **replaced from scratch** (e.g., AuthN/AuthZ, legacy session or mailer plumbing), record only their external boundary/contract and skip dissecting their legacy internals.
- Ground in the **target** reality first when a target codebase exists: inspect dependency manifests (`package.json`, `composer.json`, `go.mod`, etc.) for exact installed versions, read `AGENTS.md`/`CLAUDE.md` and relevant `accepted` ADRs in `docs/adr/`, and inspect 1–2 representative modern features to learn real target idioms, conventions, and shared primitives. Verify target library capabilities against installed types/docs (or web search when available) rather than guessing from memory.

**Enforce clean-room separation and break anchoring bias.**
- **Never translate legacy architecture into the target.** Strip out legacy framework constructs, state-management hacks, UI widget habits, service singletons, and historical workarounds — never prescribe target equivalents of legacy classes, watchers, modals, or folder layouts.
- **Keep two layers strictly separate:**
  1. *Behavioral Core (implementation-free):* real user goals and workflows, verified domain rules and non-obvious edge cases (*Chesterton's Fence* — why a guard, quirk, calculation, or validation exists), data models and API/wire contracts, side effects (exports, emails, file storage, background jobs), permissions/roles/access rules, i18n/locale nuances, and external entry/exit points (navigation links, deep-links, webhooks, cross-app links, cutover touchpoints).
  2. *Triage & First-Principles Redesign:* classify capabilities into **Modernize** (keep domain intent, redesign cleanly), **Drop Candidate** (strictly separate *code-evidenced dead/unrouted/unreachable* from *product-check needed* — never guess production usage from static code alone), and **Replace from Scratch** (foundations rebuilt natively on the target stack). For everything kept, ask *"If we built this capability cleanly from scratch today on this target stack, what would the best UX, workflow, and architecture look like?"*
- **Hold clear frontiers and altitude:**
  - Treat existing shared/external contracts (live APIs, shared database schemas, external URLs/deep-links) as stable by default — yet explicitly challenge them with frontier flags (`[API Change]`, `[Cutover]`, `[Breaking]`, `[New Dependency]`, `[Drop?]`, `[Replace from Scratch]`) whenever a bounded boundary change unlocks substantially better UX or simpler logic.
  - Keep UI/UX proposals **structural and behavioral** (information hierarchy, workflows, URL/state model, interaction patterns, target primitives) — leave visual layouts, wireframes, and interactive browser prototypes to `align` (and `refs/` in `spec`).

**Scale cleanly from whole applications to single features.**
- **Whole application or broad multi-module scope → Capability & Triage Map:** do not drown in field-level detail for features that may be dropped or rebuilt from scratch. Group the legacy system by **domain capabilities and user workflows** (never by legacy folder or controller structure):
  - When subagents are available, fan out read-only explorers per legacy area so the main conversation context stays free of legacy code baggage; without subagents, map entrypoints, routes, and models breadth-first before sampling details.
  - Classify each capability (`Modernize`, `Drop Candidate`, `Replace from Scratch`), note rough complexity and cross-cutting couplings (shared tables, external callers, auth/tenant boundaries), and propose independent, right-sized migration slices so the user can decide what to drop and run `transmute` deeply one slice at a time.
- **Focused scope (page, module, or chosen slice) → Deep Clean-Room Brief:**
  - When subagents are available, offload reading heavy legacy source code to read-only explorer subagents — having them trace callers, guards, tests, and git history for *Chesterton's Fence* and return only clean-room behavioral findings, verified edge cases, and legacy smells so raw legacy code does not pollute the main context ahead of `align`. Without subagents, inspect the source completely (routes, views/components, controllers/services, guards, API calls, i18n, tests, comments) before synthesizing.
  - **Verify against Chesterton's Fence:** distinguish genuine domain constraints (real bug workarounds, external API quirks, regulatory/billing invariants) from accidental legacy bugs or framework hacks. Preserve real constraints explicitly; list accidental baggage for demolition.

**Report for decisions, then stop.**
- Match the user's conversation language.
- Structure the report for the active mode (omitting empty subsections), ending with **continuously numbered decision points (`#1`, `#2`, `#3`…)** ready to feed directly into `align`:
  - *Whole-app / Triage mode:*
    - `## Summary` — source → target, capability count, and headline triage split (modernize / drop candidates / replace from scratch).
    - `### Capability & Triage Map` — grouped by domain capability with classification, code-evidenced vs. product-check drop rationale, key couplings, and suggested migration slices/order.
    - `### Decisions for Align` — numbered `#1`, `#2`… covering drop confirmations, replace-from-scratch boundaries, and slice priority.
    - `### Verification & Blind Spots` — what was inspected vs. what static code cannot verify (e.g., production usage, external callers in uninspected repos).
  - *Focused Feature / Module mode:*
    - `## Summary` — source → target, core domain purpose in 1–2 sentences, headline redesign shift, and key risk/cutover note.
    - `### Behavioral Core (Clean-Room Contract)` — user goals/workflows, verified domain rules and *Chesterton's Fence* edge cases, data/API contracts, side effects, permissions/access rules, and entry/exit/cutover boundaries — strictly free of legacy implementation patterns.
    - `### Triage & Demolition List` — feature-level drop candidates (code-evidenced dead vs. product-check needed), legacy constructs/workarounds explicitly marked *do not port*, and any replace-from-scratch parts.
    - `### First-Principles Target Redesign` — structural UX, workflow, and target-idiomatic architectural proposals grounded in the target stack's real patterns and installed versions.
    - `### Decisions for Align` — numbered `#1`, `#2`… with concrete trade-offs and frontier flags (`[Drop?]`, `[Replace from Scratch]`, `[API Change]`, `[Cutover]`, `[Breaking]`, `[New Dependency]`) so follow-ups like `"Align on #1–#4"` are unambiguous.
    - `### Verification & Blind Spots` — what was traced and verified (source paths, target stack/patterns, contracts) plus honest gaps (runtime usage, callers outside inspected repos, greenfield assumptions).
- Stop once reported.

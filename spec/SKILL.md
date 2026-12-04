---
name: spec
description: Freeze a settled alignment into a self-contained, disposable change spec in `.changes/<slug>/` for downstream coding agents. Use after alignment is complete, before implementation or slicing.
---

Distill the settled understanding into `.changes/<slug>/` so fresh agent sessions can execute without the prior conversation. Your only job here is lossless capture — do not implement, slice into tasks, re-interview the user, or edit project files outside `.changes/<slug>/`.

**Write `.changes/<slug>/spec.md` for zero ambiguity and zero filler.**
- Be complete and dense: capture every settled goal, behavior, edge case, constraint, and non-goal accurately — as long as needed for full fidelity, never padded with prose, boilerplate user stories, or empty template sections.
- Include only what a fresh agent cannot infer from the codebase; do not explain existing code.
- Specify **what** must hold and **how to verify it** (observable behavior, invariants, acceptance criteria), not **how** to implement it — avoid speculative file paths, symbol names, or step-by-step code plans unless explicitly decided.
- Distinguish **locked decisions** (with a brief *why*, so downstream agents do not undo them) from **assumed defaults** (explicitly marked open to better codebase-informed choices).
- If the alignment settled a durable, cross-cutting, hard-to-reverse architectural decision (not routine feature details), include its context, rejected alternatives, and consequences in `spec.md` and tag it as an `ADR` candidate so it can be recorded in `docs/adr/` once validated during implementation.

**Preserve tangible references in `.changes/<slug>/refs/`.**
- If alignment produced or relied on concrete artifacts (one or more UI prototypes/screens, screenshots, diagrams, sample payloads), copy or save them intact into `.changes/<slug>/refs/` with clear names.
- Never translate visual or structural artifacts into prose. In `spec.md`, map each file in `refs/` (and any shared visual rules across screens) to its scope, stating what is **binding** (e.g., layout, tokens, hierarchy, interactions) and what is **placeholder/mock** or must map to existing codebase components and patterns.

**Verify and stop.**
- Spot-check assumptions against the codebase where needed. Never silently invent unsettled requirements or paper over contradictions.
- Once written, stop. Report concisely the `.changes/<slug>/` path and created files — and surface only genuine gaps, contradictions, or ambiguities uncovered while writing.

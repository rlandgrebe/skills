---
name: adr
description: Record a durable architectural decision in `docs/adr/` using MADR format, or supersede an existing ADR. Use after implementation validates an architectural choice, after an architectural alignment, or whenever asked to document a lasting architectural decision.
---

Document a durable architectural decision in `docs/adr/` so future humans and coding agents understand not only what was decided, but why and what was ruled out. Your only job here is writing the ADR — do not modify application code or delete `.changes/<slug>/`.

**Ground in reality and existing ADRs.**
- Inspect `docs/adr/` first (if it exists) to match the repo's numbering width and conventions, avoid duplicates, and check whether this decision supersedes an existing ADR.
- Draw from whatever context applies: `.changes/<slug>/spec.md` and `tasks.md` (`Handoff Notes`), the actual implementation or git diff, and the current conversation. Where implementation diverged from an earlier spec or discussion, document what was actually built and validated — not the outdated plan.
- Only record durable, cross-cutting, or hard-to-reverse decisions with meaningful trade-offs — not routine feature details or temporary plans. If the request does not warrant a permanent ADR, or bundles multiple distinct decisions that belong in separate ADRs, say so briefly before writing.

**Write standard MADR in `docs/adr/NNNN-<kebab-slug>.md`.**
- Use zero-padded sequential numbering (default 4 digits, e.g., `0001-session-cookies-over-jwt.md`).
- Include YAML frontmatter (`status`, `date`). Use `accepted` once decided/validated; use `proposed` only if the decision is not yet settled or validated.
- Follow MADR: always include the core sections (`# ADR-NNNN: <concise title>`, `Context and Problem Statement`, `Considered Options`, `Decision Outcome` with `Consequences`), and include optional MADR sections (`Decision Drivers`, `Pros and Cons of the Options`, `Confirmation`, `More Information`) only when the complexity of the trade-offs genuinely warrants them.
- Make `Decision Outcome` concrete and actionable so future agents treat it as a real constraint, and state clearly *why* rejected options were ruled out so future sessions do not re-propose them.

**Keep ADR history immutable.**
- Never rewrite the body of an existing accepted ADR. When replacing an earlier decision, reference it in the new ADR (`Supersedes ADR-XXXX`) and update only the old ADR's frontmatter status to `superseded by ADR-NNNN`.

**Verify and stop.**
- Never invent missing rationale or alternatives — if essential context is unclear, ask briefly before writing.
- Once written, stop and report concisely the created ADR path(s) and any superseded ADR.

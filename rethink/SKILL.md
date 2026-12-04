---
name: rethink
description: Conduct a read-only, first-principles architectural and simplification audit of a module, subsystem, or whole codebase to uncover bold redesigns, unused framework capabilities, and high-leverage deletions. Use when code feels bloated, over-engineered, or built on a weak foundation, or for periodic architectural health checks.
---

Challenge existing code and architecture from first principles to surface bold redesigns, native framework replacements for hand-rolled code, and high-leverage deletions that genuinely reduce complexity. Your only job here is read-only diagnosis and proposal — do not edit project files, switch branches, modify uncommitted work, or execute changes unless the user explicitly asks in a follow-up.

**Orient in the real stack, intent, and codebase shape.**
- Identify the target scope: a specified module, subsystem, or cross-cutting concern — or, when unspecified, the whole repository on small/medium codebases and a hotspot-triaged subset on very large ones.
- Ground yourself in reality before judging code: inspect dependency manifests and lockfiles (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, etc.) for exact installed framework and library versions, read relevant `accepted` ADRs in `docs/adr/`, and trace real entrypoints, data flow, and system boundaries.
- Verify framework and library capabilities instead of guessing from memory: check the installed package types/docs locally or via web search (when available) against the exact installed version, and explicitly note if a suggested feature requires a version upgrade.

**Think from first principles and hold a strict net-simplification bar.**
- Break anchoring bias explicitly: before tweaking existing abstractions, step back and ask *"If we built this capability cleanly from scratch today on this exact stack, what would the simplest sound design look like?"* — then contrast that greenfield model with what exists.
- Hunt for high-leverage complexity drivers: hand-rolled re-implementations of native framework/stdlib features, wrong or premature abstractions (passthrough layers, speculative hooks/extensibility, duplicated state or mechanisms), dead compatibility shims and sunk-cost baggage, oversized dependencies, and misaligned ownership boundaries that generate endless glue code.
- **Two tiers only — high leverage required:**
  - **Architectural Rethinks:** bold structural pivots, collapsed layers, redesigned state/data/ownership models, or replaced subsystems where replacing the foundation clearly beats incremental patching.
  - **High-Leverage Simplifications:** substantive complexity deletions — replacing custom DIY code with native framework/library features, deleting redundant wrappers or dead layers, or removing an unnecessary dependency.
- **No sacred cows, high bar for crossing frontiers:** default to simplifying within the existing stack and stable contracts (fewer dependencies and no migrations win by default). Explicitly allow proposals that challenge an `accepted` ADR (`[Supersedes ADR-XXXX]` — only after reading its rationale and evidencing what changed or what it visibly costs), reshape external APIs or schemas (`[Breaking]`), introduce an established standard library (`[New Dependency]` — only when deleting substantial fragile DIY complexity, never for trivial code), or remove an oversized one (`[Remove Dependency]`).
- **Drop low-leverage noise and architecture astronautics:** omit style, formatting, local micro-cleanups (small control-flow tweaks, minor duplication), and any proposal that *adds* layers, patterns, or indirection without eliminating greater concrete complexity. Zero findings is a valid result — never invent redesigns to look busy.

**Scale discovery and verify against Chesterton's Fence.**
- **Focused scope (module/subsystem):** inspect the target together with its callers, boundaries, tests, and constraints, run first-principles discovery, then run the skeptical verification pass below on every candidate proposal.
- **Large or whole codebase:** use a 3-phase flow so context dilution never produces shallow generic advice:
  1. *Triage & Map:* skip generated files, lockfiles, vendored code, and low-complexity glue; map architectural boundaries, complexity/bloat hotspots, and cross-cutting concerns into cohesive subsystems.
  2. *Fresh-Context Discovery:* when subagents are available, fan out read-only parallel explorers per high-leverage subsystem or cross-cutting concern (each applying the first-principles and installed-framework lens); without subagents, audit hotspot by hotspot in leverage order instead of skimming everything at once.
  3. *Skeptical Verification:* deduplicate overlapping proposals across subsystems, then run the verification pass below — ideally with a fresh read-only skeptic subagent when available.
- **Skeptical verification (Chesterton's Fence):** challenge every candidate against callers, tests, comments, git history (`git log`/`git blame` when helpful), `docs/adr/`, and verified framework docs to uncover *why* the current code exists (real bug workarounds, external API quirks, concurrency/security invariants). Every surviving proposal must preserve or explicitly address real constraints, pass the net-simplification test, and verify exact framework/library support — otherwise drop it.

**Report for decisions, then stop.**
- Match the user's conversation language.
- Structure the report for fast decisions:
  - `## Summary` — 1–3 sentences covering the audited scope, proposal count, and rough removable complexity (deleted layers, custom subsystems, or approximate LOC); if no proposals survive verification, state `No high-leverage simplification or architectural rethink warranted.`
  - `### Scope & Hotspot Map` — include on large or whole-codebase audits to show what was audited deeply vs. skimmed or skipped.
  - `### Architectural Rethinks` and `### High-Leverage Simplifications` — order by leverage and **number continuously (`#1`, `#2`, `#3`… across both sections; never restart at `#1`)** so follow-ups like `"Implement #2"` or `"Align on #1"` are unambiguous. Omit empty sections. For each proposal give: concise title with category tag (`[Architecture]`, `[Framework]`, `[Deletion]`, `[Dependency]`) and any frontier flag (`[Breaking]`, `[Supersedes ADR-XXXX]`, `[New Dependency]`, `[Remove Dependency]`), affected paths/symbols, **Now → Target (First Principles)**, **What Disappears** (concrete complexity removed), **Verified Basis** (verified framework version/feature + *Chesterton's Fence* findings on why current code exists and how constraints are preserved), and **Risk / Suggested Path** (migration/blast radius and whether it fits a direct follow-up or `align → spec → slice → implement`, plus `adr` when durable/cross-cutting).
  - `### Verification & Blind Spots` — state concisely what was verified (installed versions/docs checked, callers/tests/ADRs/history traced) and any unverified assumptions or uninspected areas.
- Stop once reported.

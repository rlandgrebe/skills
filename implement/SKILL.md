---
name: implement
description: Implement and verify a change or a selected slice from a change folder in `.changes/` or directly from a settled alignment.
---

Implement the requested change cleanly, grounded in the codebase and verified against its acceptance criteria. Your job here is execution and verification — do not edit `spec.md`, write ADRs, or delete `.changes/<slug>/`.

**Orient before editing.**
- Read `.changes/<slug>/spec.md`, `tasks.md` including `Handoff Notes`, relevant `refs/` artifacts and accepted ADRs. For a legacy change without a task plan, use its spec directly. For a small change without a folder, use the settled conversation.
- Inspect the relevant codebase first so your implementation follows existing architecture, design-system components, and conventions.
- For any slice, including a named one, check readiness first. Every prerequisite in `depends_on` must be verified (`[x]`). Check `blocked_by` against the spec and confirm required inputs are available. Before resuming `[~]`, inspect work already in progress. If blocked, report what is missing and continue only independent work within the requested scope.
- Match execution to the scope:
  - Work directly without subagents for small changes or single-slice requests — only delegate when parallel execution or fresh per-slice context genuinely pays off.
  - For multiple slices with subagents, coordinate independent ready slices (`[ ]`) in parallel. Use isolated workspaces when available. In a shared workspace require disjoint file ownership. Integrate and verify the combined state after each wave. Recompute readiness until no ready work remains.
  - Without subagents, complete the requested slice if ready or, when none was specified, the next ready slice. Stop so each session ends cleanly.

**Respect the contract, keep engineering freedom.**
- Treat **locked decisions** and **out-of-scope** boundaries in `spec.md` as binding; leave unrelated code untouched.
- Use your own engineering judgment on implementation details and **open defaults** where the codebase suggests a better fit — record any notable adjustment in `Handoff Notes` (or your summary).
- For artifacts in `refs/`, honor what `spec.md` marks as binding while translating placeholders and mock styles into the repo's real components, tokens, and data flows.
- Stop the affected work and surface any contradiction, missing requirement or broken assumption in the spec.

**Verify for real, then hand off cleanly.**
- Verify every applicable acceptance criterion and any slice-specific checks. For structured tasks, resolve `covers` IDs in `spec.md` and run the checks in `verify`. Check shared constraints and regressions too. Use appropriate tests, typechecks, build/lint and visual/runtime verification against `refs/` where tools allow. Never mark work done with failing or skipped checks.
- If using `tasks.md`, update the slice status (`[ ]` → `[~]` → `[x]`) and append concise `Handoff Notes` only for non-obvious discoveries, gotchas, or open-default adjustments — when delegating to subagents, only the coordinator writes to `tasks.md`.
- Report the slices completed, evidence for their acceptance criteria and any remaining or blocked work. Before declaring the change complete, check the integrated result against the full contract. Flag any `ADR` candidates from `spec.md` or durable architectural decisions surfaced during implementation as ready for `adr`. Keep the change folder available to `change-review` and `adr` until cleanup before merge.

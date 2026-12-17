---
name: implement
description: Implement a change from `.changes/<slug>/` (spec, optional tasks, and refs) or directly from a settled alignment, verifying the result without micromanaging how the code is written.
---

Implement the requested change cleanly, grounded in the codebase and verified against its acceptance criteria. Your job here is execution and verification — do not edit `spec.md`, write ADRs, or delete `.changes/<slug>/`.

**Orient before editing.**
- Read the active inputs: `.changes/<slug>/spec.md`, any `refs/` artifacts, `.changes/<slug>/tasks.md` (including `Handoff Notes`), and relevant `accepted` ADRs in `docs/adr/` — or the settled conversation when implementing a small change directly without a change folder.
- Inspect the relevant codebase first so your implementation follows existing architecture, design-system components, and conventions.
- Match execution to the scope:
  - Work directly without subagents for small changes or single-slice requests — only delegate when parallel execution or fresh per-slice context genuinely pays off.
  - When `tasks.md` has multiple slices (and no single slice was requested) and subagents are available, act as coordinator and work wave by wave until done: run independent unblocked slices (`[ ]` whose `depends_on` are complete) in parallel via subagents (using isolated workspaces/worktrees when available, or only when file ownership does not overlap), integrate their work, and verify the combined state after each wave.
  - Without subagents, complete the next unblocked slice in `tasks.md` and stop so each session ends cleanly.

**Respect the contract, keep engineering freedom.**
- Treat **locked decisions** and **out-of-scope** boundaries in `spec.md` as binding; leave unrelated code untouched.
- Use your own engineering judgment on implementation details and **open defaults** where the codebase suggests a better fit — record any notable adjustment in `Handoff Notes` (or your summary).
- For artifacts in `refs/`, honor what `spec.md` marks as binding while translating placeholders and mock styles into the repo's real components, tokens, and data flows.
- Never silently work around a real contradiction, missing requirement, or broken assumption in the spec — stop and surface it to the user.

**Verify for real, then hand off cleanly.**
- Verify every relevant acceptance criterion (and the slice's "done when") using actual checks — appropriate tests, typechecks, build/lint, and visual/runtime verification against `refs/` where tools allow. Choose the testing approach that fits the change rather than forcing a rigid ritual; never mark work done with failing or skipped checks.
- If using `tasks.md`, update the slice status (`[ ]` → `[~]` → `[x]`) and append concise `Handoff Notes` only for non-obvious discoveries, gotchas, or open-default adjustments — when delegating to subagents, only the coordinator writes to `tasks.md`.
- Summarize concisely what was implemented and verified. When the change is complete, explicitly flag any `ADR` candidates from `spec.md` — or durable architectural decisions surfaced during implementation — as ready for `adr`, and note that `.changes/<slug>/` remains available to `change-review` and `adr` until cleanup before merge.

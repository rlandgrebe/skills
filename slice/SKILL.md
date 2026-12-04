---
name: slice
description: Break a substantial change spec in `.changes/<slug>/spec.md` into coarse, independently verifiable work packages in `.changes/<slug>/tasks.md` for multi-session or multi-agent execution. Optional step for larger changes.
---

Read `.changes/<slug>/spec.md` (along with any files in `refs/`) and the relevant parts of the codebase, then write `.changes/<slug>/tasks.md`. Your only job here is work decomposition — do not implement, edit `spec.md`, or modify project code.

**Slice for reliable execution, not micro-management.**
- Aim for coarse, session-sized work packages — each completable by one agent in one session, never micro-checklists. Let the size of the change dictate the number of slices; if the change fits comfortably in a single session, tell the user instead of forcing artificial slices.
- Every slice must leave the codebase working and independently verifiable — compiling and passing its own tests or checks, with no half-wired dead code and no separate "write tests at the end" slice.
- Choose the cut that fits the change rather than forcing a single pattern:
  - Use **thin foundational slices** first when shared infrastructure, auth/security plumbing, or core contracts genuinely unblock multiple downstream slices (build only what those slices need, verified immediately).
  - Cut **end-to-end by observable capability** where user-facing or feature behavior is the main work, surfacing integration risk early.
  - Align boundaries with low coupling and clean ownership so independent slices can run in parallel without colliding in the same files.

**Keep `.changes/<slug>/tasks.md` lean and DRY.**
- `spec.md` stays the single source of truth — reference its sections and `refs/` files rather than copying requirements into tasks.
- For each slice, include: ID and status (`[ ]` / `[~]` / `[x]`), outcome-focused title, concise scope/outcome, explicit `depends_on` (or `none` if parallelizable), and concrete verification ("done when").
- Specify outcomes and boundaries, not file-by-file edits or implementation steps — leave the *how* to the implementing agent.
- End with an empty `## Handoff Notes` section for future sessions to record only non-obvious discoveries, gotchas, or adjustments to open defaults.

**Check the spec and stop.**
- Treat fresh-context slicing as a reality check on `spec.md`: if an ambiguity or codebase conflict blocks a clean cut, flag it instead of guessing.
- Once written, stop and summarize concisely the slice graph (sequence and parallel opportunities) plus any flagged spec gaps.

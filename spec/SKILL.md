---
name: spec
description: Write or update a change spec and its implementation tasks together. Use after alignment to prepare a handoff for coding agents or to split an existing spec into independently verifiable slices.
---

# Specify and slice a change

Leave **both** `spec.md` and `tasks.md` in `.changes/<slug>/`, even for one slice. A fresh agent should be able to pick up the work with just this folder and the repository. Write only inside this change folder. Stop before implementation.

## Ground the change

Start from the settled conversation, supplied brief or existing spec. Reuse the matching folder or choose a short kebab-case slug. Read existing artifacts first. Check relevant project instructions, accepted ADRs, callers, tests and available verification commands. Resolve factual gaps from evidence without reopening settled decisions. Distinguish current behavior from the requested change.

On revision, update the pair in place. Preserve IDs, user edits, progress, references and handoff notes. When requirements change after verification, capture the extra work and regression checks in a new pending slice. When a blocker clears, update the contract and remove the blocker from the plan.

## Write the contract in `spec.md`

Open with the problem, who is affected and what success changes for them. Keep the user's terminology. Preserve every settled requirement. Omit empty sections, codebase tours and speculative implementation choices.

- **Acceptance.** Give each independently testable behavior or invariant a stable ID. State the condition, action and observable result. Include meaningful failure paths, boundary cases and behavior that must survive the change.
- **Boundaries.** Record constraints and explicit exclusions. Separate locked decisions and their rationale from open defaults that codebase evidence may improve. For durable, cross-cutting architectural choices, flag an `ADR` candidate with the known context, rejected alternatives and consequences.
- **References.** Preserve original screens, prototypes, diagrams and sample payloads intact in `refs/`. Link each to its scope. Distinguish binding details and shared rules from mock content and placeholders to map to existing components. Flag missing sources instead of reconstructing them.
- **Blockers.** Record unresolved conflicts or open questions that change what would pass, plus missing inputs that prevent work from starting (e.g. a required client repo). Give each a stable ID such as `Q1`. State the impact and what would resolve it. Label disputed behavior as provisional. Leave reversible implementation choices open.

```markdown
## Acceptance

- **AC1** After renaming a saved view, reloading its original URL shows the new name and the same filters.
- **AC2** Submitting a blank name shows a validation error and leaves the saved name unchanged.
```

## Derive the plan in `tasks.md`

Use the fewest slices that each fit one agent session. Prefer an end-to-end capability that exposes integration risk early. Split out a thin shared contract only when it unblocks other work and can be verified on its own. Each slice includes its tests and leaves a working system. Avoid layer-by-layer checklists, unused scaffolding and final testing slices.

Use one Markdown task per slice in dependency order. Keep the field names stable.

```markdown
Read [the contract](spec.md) first.

- [ ] **S1** Rename a saved view
  - covers: AC1, AC2
  - depends_on: none
  - scope: Rename from the view menu through persistence. Leave creation untouched.
  - verify: Rename a filtered view, reload its bookmark and compare name and filters. Submit a blank name, check the error and reload to confirm the previous name survived.

## Handoff Notes
```

- Reference the acceptance IDs and relevant artifacts. Keep requirements in the spec. Describe the scope and boundaries of each slice, leaving implementation choices to the agent unless already settled.
- Give a concrete check that distinguishes success from a plausible broken implementation. Include any special fixtures or environment needed to run it. Use a small input and expected output where useful. Cite commands and code entry points only when confirmed in the repo.
- List direct prerequisite IDs in `depends_on` (e.g. `S1, S2`). Separate ownership so independent slices can run concurrently. Order unavoidable overlapping edits explicitly. Link every blocker to the affected slices with `blocked_by: Q1`. Their dependents wait automatically.
- Start new work at `[ ]`. Implementation owns `[~]` (in progress) and `[x]` (verified). End with `## Handoff Notes`, initially empty.

## Check the handoff and stop

Read the saved pair as a new agent. Trace every agreed outcome to an acceptance criterion, a responsible slice and a check. Trace each task back to the contract and remove invented scope. Check that IDs are unique, links and references resolve, and dependencies are acyclic. A pending slice is ready when all prerequisites are verified and it has no blockers. Simulate starting the next ready slice using only the folder and repository.

Report the folder and files, ready slices, meaningful parallel or sequential work and any real blockers. Distinguish planned checks from results.

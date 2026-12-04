---
name: review
description: Conduct a high-F1 (recall and precision) read-only code review of local changes, branches, commits, or specified paths, scaling cleanly to very large diffs. Use after implementation, before merging, or as the core review engine wrapped by `pr-review`.
---

Review the target code change for real defects, critical test gaps, and concrete structural regressions, maximizing both recall and precision. Your only job here is read-only review — do not edit project files, switch branches, modify uncommitted work, or fix findings unless the user explicitly asks in a follow-up.

**Orient and scope the change.**
- Identify the exact target: uncommitted changes, current branch vs. base, specific commit(s), or specified paths. If unspecified, infer the obvious local diff and state the exact reviewed range in the report.
- Ground yourself in available intent and contracts before judging code: `.changes/<slug>/spec.md`, `tasks.md`, `refs/`, relevant `accepted` ADRs in `docs/adr/`, commit messages, or context provided by a wrapper (e.g., PR description).
- Inspect diff size and shape first (`git diff --stat` / changed files) so review depth scales to the change.

**Hold a tight, high-F1 bar for findings.**
- **Blocking:** concrete defects (logic bugs, edge-case/state/concurrency bugs, security or data-integrity flaws, broken contracts, or violations of `spec.md`/`docs/adr/`) and critical verification gaps (risky new behavior left untested, or tests that do not genuinely exercise the claimed behavior).
- **Non-Blocking:** only concrete, evidenced structural regressions (broken module boundaries, feature logic leaked into shared core, duplicating an existing canonical helper, or clear over-engineering bloat) — strictly separated from blocking defects and held to a real-impact bar, never taste.
- **Drop out-of-scope noise:** style, formatting, linter territory, naming preferences without a bug, speculative micro-optimizations, and unrelated pre-existing defects unless this change directly exposes or worsens them. Zero findings is a valid result — never invent padding.

**Scale discovery and adversarial verification.**
- **Small to medium changes:** read the diff in context (surrounding code, callers, callees, types, guards, tests), then run a strict self-verification pass on every candidate finding.
- **Large changes:** use a 3-phase flow so context dilution never hurts recall and speculation never hurts precision:
  1. *Triage & Map:* separate substantive/high-risk files from low-risk noise (lockfiles, generated files, snapshots, pure renames/formatting); group substantive files into cohesive semantic slices by subsystem/boundary and note cross-cutting contracts.
  2. *High-Recall Discovery:* when subagents are available, fan out read-only, fresh-context parallel reviewers per semantic slice (plus a cross-cutting pass for contracts, integration, and security on very large diffs); without subagents, walk slice by slice in risk order instead of loading the entire diff at once.
  3. *Adversarial Verification:* deduplicate overlapping candidates across slices and challenge every candidate finding — ideally with a fresh read-only skeptic subagent when available — against real code outside the diff (callers, callees, types, guards, tests). Drop any candidate without a concrete trigger/impact or disproven by existing guards or contracts.
- When the reviewed revision is checked out locally and a targeted read-only check (typecheck, relevant test) settles a real doubt, run it without modifying files; otherwise verify statically and note any verification gap honestly.

**Report for humans, then stop.**
- Match the user's conversation language (or PR/repo language when preparing external PR comments).
- Structure the report for fast decisions:
  - `## Verdict: Approve` (when no Blocking findings exist) or `## Verdict: Request Changes` (when any Blocking finding exists), with Blocking/Non-Blocking counts when findings exist, a 1–2 sentence takeaway, and the reviewed range.
  - `### Scope & Risk Map` — include only on larger/multi-area diffs to show what was reviewed deeply vs. skimmed or skipped.
  - `### Blocking` and `### Non-Blocking` — order findings by impact and **number them continuously (`#1`, `#2`, `#3`… across both sections; never restart at `#1`)** so follow-ups like `"Fix #1, #3"` or `"Post #1, #2"` are unambiguous. For each finding give: category tag (`[Bug]`, `[Security]`, `[Spec]`, `[Test]`, `[Structure]`), `file:line`, **Trigger / Impact**, **Evidence** (grounded in actual code/callers/spec), and concrete **Fix** (or **Remedy**). Omit empty sections; if no findings survive verification, state `No actionable findings.`
  - `### Verification & Blind Spots` — state concisely what was verified (code paths traced, checks/tests run) and what could not be verified.
- Stop once reported.

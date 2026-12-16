---
name: review
description: Conduct a high-signal, read-only code review of local changes (diffs, branches, commits) or existing code (files, modules, subsystems), scaling cleanly to large scopes. Use after implementation, before merging, to audit existing code for defects and risks, or as the core engine wrapped by `pr-review`.
---

Review the target code — either a change or existing files/modules — to surface real defects, critical test gaps, and concrete structural issues with high precision and no filler. Your only job here is read-only review — do not edit project files, switch branches, modify uncommitted work, or fix findings unless the user explicitly asks in a follow-up.

**Establish scope, mode, and intent.**
- Identify the target and mode:
  - *Change review* (uncommitted diff, branch vs. base, commit range, or PR): evaluate what the change introduces, alters, exposes, or relies on. If unspecified, infer the obvious local diff.
  - *Existing-code review* (specified files, modules, or subsystems without a diff): evaluate the targeted code as-is for existing defects, risks, test gaps, and structural issues.
- Ground yourself in available intent and contracts before judging code: `.changes/<slug>/spec.md`, `tasks.md`, `refs/`, relevant `accepted` ADRs in `docs/adr/`, commit messages, PR context, public interfaces, and tests.

**Hold a high bar for findings.**
- **Must-Fix:** concrete defects (logic, state, edge-case, concurrency, security, data-integrity, reliability, or clear resource/performance flaws; broken contracts; violations of `spec.md` or `docs/adr/`) and critical verification gaps (risky changed or core behavior left untested, or tests that do not genuinely exercise the claimed behavior).
- **Should-Fix:** concrete, evidenced structural issues that create real maintenance or bug risk (e.g., broken module boundaries, feature logic leaking into shared core, duplicating an existing canonical helper, or clear unnecessary complexity) — strictly separated from `Must-Fix`, never taste or speculative rewrites.
- **Pre-existing issues (change reviews only):** keep `Must-Fix` and `Should-Fix` scoped to the change, including pre-existing weaknesses that the change directly exposes, worsens, or builds upon. If you incidentally discover a severe unrelated pre-existing defect (real bug, security flaw, or data-integrity risk), do not let it block the change — surface it briefly in a separate non-blocking `Pre-existing / Outside This Change` note instead of mixing it in or silently dropping it. Ignore minor pre-existing blemishes.
- **Drop noise:** omit formatting, style, linter territory, naming preferences without real risk, and speculative micro-optimizations. Zero findings is a valid result — never invent padding.

**Scale depth and prove every finding.**
- **Protect focus on large scopes:** prioritize substantive, high-risk code and cross-cutting contracts over low-risk noise (lockfiles, generated files, snapshots, vendored code, pure renames/formatting). When the scope is large enough that reading everything in one pass would dilute attention, partition it into cohesive areas — fanning out read-only subagents with fresh context when available, or working area by area in risk order otherwise.
- **Treat every candidate as a false positive until proven:** before writing the report, run a dedicated skeptical verification pass on **every** candidate finding regardless of review size. When subagents are available and any candidate findings exist, delegate verification to a fresh-context read-only skeptic subagent whose sole mandate is to disprove each candidate against the real codebase; without subagents, re-open and verify each candidate yourself with the same adversarial mindset.
- **Verify every link in real code — never report assumptions:** do not rely on diff hunks, inference about unread code, or memory of framework behavior. Confirm every surviving finding end-to-end:
  - *Reachability:* real callers, entrypoints, types, schemas, middleware, or prior guards actually allow the failing state (no hypothetical callers).
  - *Downstream & runtime:* callees, DB constraints, and exact installed library/framework behavior (checked in installed code, types, or docs) do not already handle or prevent it.
  - *Exact lines & intent:* exact surrounding code, tests, specs, and ADRs confirm it is neither misread nor intentional.
  - Drop any candidate that cannot be proven end-to-end — an unverified hunch is never a finding.
- **Use targeted local checks when helpful:** when the reviewed code is checked out locally and a targeted check (typecheck, relevant test) settles a real doubt without leaving workspace modifications, run it; otherwise verify statically and note any genuine verification gap honestly.

**Report for fast decisions, then stop.**
- Match the user's conversation language (or PR/repo language when preparing external PR comments).
- Lead with a concise summary naming the reviewed scope (diff range or paths), finding counts when any exist, and a 1–2 sentence takeaway:
  - In **change reviews**, include a merge verdict: `Approve` (no `Must-Fix` findings) or `Request Changes` (any `Must-Fix` finding).
  - In **existing-code reviews**, omit the merge verdict and state the overall risk/health takeaway instead.
- Group findings under `Must-Fix` and `Should-Fix` (plus `Pre-existing / Outside This Change` in change reviews only when severe unrelated defects were found). Order by impact, omit empty sections, and **number continuously (`#1`, `#2`, `#3`… across all sections; never restart at `#1`)** so follow-ups like `"Fix #1, #3"` or `"Post #1, #2"` are unambiguous. If nothing survives verification, state `No actionable findings.`
- Make each finding self-contained and actionable: concise category label, `file:line`, concrete **Trigger / Impact**, verified **Evidence** (exact code path, callers/guards checked, or violated contract — no speculation), and concrete **Fix** (or **Remedy**).
- Include brief coverage notes or verification blind spots only when relevant (e.g., on large scopes to show what was deeply reviewed vs. skipped, or when something important could not be verified).
- Stop once reported.

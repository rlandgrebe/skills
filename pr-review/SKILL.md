---
name: pr-review
description: Review a pull request by wrapping the `review` skill with PR context intake, existing-thread deduplication, and opt-in comment posting. Use when asked to review a PR by number, URL, or branch.
---

Review a pull request using the `review` skill in change-review mode, adding PR context intake, thread deduplication, and safe opt-in posting. Your only job here is PR review — never mutate the user's local working tree or active branch, and never post comments or submit a review remotely without explicit confirmation.

**Load `review` and gather PR context safely.**
- Load and follow the `review` skill (in change-review mode) for finding criteria, large-scope partitioning, finding verification, and report structure.
- Collect full PR context via the available forge CLI (`gh`, `glab`, or forge MCP tool), falling back cleanly to git refs or a user-provided diff/URL when no CLI is available: title, description, linked issues, base/head refs, CI/check status, and all existing review threads/comments.
- Never switch branches, stash, or touch uncommitted local work to inspect a PR. When surrounding code context (callers, guards, types) is needed to verify a candidate finding and the PR head is not already checked out, inspect the fetched ref read-only (e.g., `git fetch` + `git show`, or a temporary read-only worktree cleaned up afterward); if full head context cannot be reached locally, note that blind spot in the report.

**Adapt the review to PR collaboration.**
- **Suppress duplicates:** check existing PR review comments and omit findings already raised, answered, or intentionally accepted in the discussion — unless a claimed fix is still broken.
- **Brief PR orientation:** when the PR is large or its description is sparse/missing, add a concise 2–3 bullet summary of what changes and why right after the summary — never a verbose file-by-file narration.
- Phrase findings objectively and constructively around the code (comment-ready for external authors, never lecturing).

**Report locally and stop — post only on explicit confirmation.**
- Present the full `review`-format report locally in the conversation, noting the PR identifier and base→head refs, with continuous `#1`, `#2`, `#3`… numbering across `Must-Fix`, `Should-Fix`, and any `Pre-existing / Outside This Change` note (which stays local and non-blocking unless explicitly selected).
- Stop without posting. Briefly note that you can submit selected findings (e.g., `"Post #1, #3 as pending draft"` / `"comment"` / `"request changes"`) if the user confirms.
- Only after explicit confirmation: match the PR/repo language, verify exact line anchors against the current PR head diff before submitting, post only the user-selected findings with the requested review state (preferring a pending draft when unspecified), and fall back to clean copy-paste-ready comments if CLI posting fails or a line cannot be anchored cleanly.

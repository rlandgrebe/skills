# Pin the comparison

Use the repository root and intended before/after pair. Clarify only consequential ambiguities. Never check out a revision in the user's tree. Prefer immutable objects or a fixed copy. Use the same versions for the diff, code, tests and surrounding context.

## Inputs

- **Local edits.** Compare HEAD (empty tree when unborn) to the combined working state including nonignored untracked files. Inspect staged and unstaged layers separately even when they cancel. Separate staging caveats from defects of the requested snapshot. For staged-only use the index for files and context, e.g. `git show :path`. For unstaged-only compare with the index.
- **History.** Compare explicit endpoints directly (`git diff A..B`). For a single commit use its parent, or an agreed parent for a merge. For branch work (`git diff A...B`) compare the unique merge base with B. Check for shallow or ambiguous history. For a true root commit use `git diff-tree --root -r --no-commit-id --name-status -z COMMIT --` directly. Read exact blobs with `git show REV:path`. Include both sides of moves, deletes, binary assets, modes and symlinks.
- **Wrapper.** Pass the comparison semantics, exact IDs or identified artifacts, access to context, plus any limits on completeness. Derive or reconcile a full inventory. A partial patch alone cannot support whole-change approval. Use the authoritative target even when the checkout differs. Keep prior reports separate until discovery ends. The wrapper must preserve verdict, scope and gaps, and check freshness again before using the result.

## Inventory

For trusted Git environments with Python 3, use the optional helper via its absolute skill directory. It emits a summary and one JSON line per entry. Use `--summary` before the mode to size a large review or recheck the fingerprint. Memory still scales with path count. Configured filters require Git with `--config-env`.

```sh
python3 -I "$SKILL_DIR/scripts/scope.py" local
python3 -I "$SKILL_DIR/scripts/scope.py" range "$BASE" "$HEAD"
python3 -I "$SKILL_DIR/scripts/scope.py" branch "$UPSTREAM" "$HEAD"
```

Local XY columns mean index and worktree. Moves appear as delete/add. One path can have separate index and untracked entries. `gaps` counts flagged rows only. Also check `skip_or_assume` (hidden paths via `git ls-files -v -z`), `gitlinks` (nested changes) and `filters_disabled` (actual payloads) separately. Their contents can change without altering the fingerprint. The helper cannot freeze the workspace or guarantee safety of untrusted Git configuration.

The helper stops on Git diagnostics, including warnings. Resolve them or establish equivalent coverage with native inventories. Carry the Git environment from SKILL.md into each shell, including workers and context reads. Even native status may invoke configured tools. Use trusted configuration in read-only isolation or obtain a safe snapshot. Verify access to required blobs. Never ignore errors or clipped output.

- Use `git --no-optional-locks diff --no-ext-diff --no-textconv --ignore-submodules=none --no-relative --name-status -z BASE HEAD --` for two pinned commits.
- For local work, `git --no-optional-locks -c core.trustctime=true -c core.checkStat=default status --porcelain=v2 -z --untracked-files=all --ignore-submodules=none` lists paths and index IDs. If Git folds names on a case-sensitive filesystem, reconcile names from `git -c core.ignoreCase=false ls-files -z --others` against the original `git check-ignore --no-index` rules before reading contents. This can enumerate large ignored trees.
- Status alone misses edits to dirty files. Compare contents of dirty and untracked regular files (e.g. `git hash-object --no-filters -- "$path"`), modes and symlink targets. Never follow links, including in parent directories. Both methods depend on Git detecting dirty paths. If filesystem metadata is unreliable, verify affected files independently or request a fixed snapshot.

Recheck moving refs and local content identities before reporting. On drift discard affected conclusions and reassign against a stable target. If instability persists, state the gap. Never combine different snapshots into one verdict.

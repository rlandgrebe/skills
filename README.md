# skills

A small, composable collection of [Agent Skills](https://agentskills.io) for software engineering with coding agents — covering alignment, specification, work slicing, implementation, architectural decision records, high-signal code/PR review, first-principles architectural audits, and clean-room legacy migration.

## Design Philosophy

- **Single responsibility with explicit stops.** Each skill owns one phase and stops cleanly when done instead of drifting into the next step.
- **High signal, zero filler.** Reviews report verified defects and identify gaps in the evidence. A review with no findings is a valid outcome.
- **Grounded in reality.** Decisions, reviews, and simplification proposals are verified against actual code, callers, tests, installed dependency versions, and existing ADRs.
- **Portable skills.** Each skill follows the standard `SKILL.md` format. Both review skills require an agent that can delegate to fresh subagents without sharing conversation history.

## Skills

### Change Delivery

| Skill | Purpose | Artifacts |
| --- | --- | --- |
| [`align`](./align/SKILL.md) | Reach genuine shared understanding of a problem, idea, or plan before taking action — read-only dialogue grounded in facts, one focused question at a time, with honest trade-offs. | *(conversation only)* |
| [`spec`](./spec/SKILL.md) | Freeze a settled alignment into a self-contained, disposable change spec distinguishing locked decisions from open defaults, while preserving tangible references intact. | `.changes/<slug>/spec.md`, `.changes/<slug>/refs/` |
| [`slice`](./slice/SKILL.md) | *(Optional)* Break a substantial spec into coarse, independently verifiable, session-sized work packages with explicit dependencies and handoff notes. | `.changes/<slug>/tasks.md` |
| [`implement`](./implement/SKILL.md) | Implement and verify a change from `.changes/<slug>/` (directly, wave-by-wave via parallel subagents, or one slice per session) or directly from a settled alignment. | Code & tests; updates `tasks.md` |
| [`adr`](./adr/SKILL.md) | Record durable, cross-cutting architectural decisions in standard [MADR](https://adr.github.io/madr/) format with immutable history and superseding support. | `docs/adr/NNNN-<slug>.md` |

### Review, Architecture & Migration

| Skill | Purpose | Output |
| --- | --- | --- |
| [`change-review`](./change-review/SKILL.md) | Review local changes, a commit range, a branch, or a supplied PR snapshot. Independent agents look for defects before seeing prior findings, then verify triggers and impact against the same revisions. | `READY`, `CHANGES_REQUESTED`, or `INCONCLUSIVE`, with evidence, required fixes, and coverage gaps |
| [`pr-review`](./pr-review/SKILL.md) | Run `change-review` on a pinned GitHub.com pull request. Recheck earlier discussions and verify that the PR is still current before reporting. | Read-only local report with the code verdict, plus separate CI results, mergeability, and policy constraints |
| [`rethink`](./rethink/SKILL.md) | Read-only, first-principles architectural and simplification audit to uncover bold redesigns, native framework replacements, and high-leverage deletions — verified against Chesterton's Fence. | Report with continuous `#1`, `#2`… proposals |
| [`transmute`](./transmute/SKILL.md) | Read-only clean-room deconstruction and first-principles redesign brief for migrating legacy pages, modules, or whole apps into a target stack — separating behavioral core, drop/replace triage, and target-idiomatic redesign before `align`. | Capability map or clean-room brief with `#1`, `#2`… decisions |

## How They Fit Together

The delivery workflow depends on the size of the change. For a GitHub.com pull request, use `pr-review` in the review step. It runs `change-review` for you.

```text
Small change:
  align ──▶ implement ──▶ change-review

Larger / multi-session change:
  align ──▶ spec ──▶ [slice] ──▶ implement ──▶ change-review ──▶ [adr]
             │         │            │                              │
             ▼         ▼            │                              ▼
     .changes/<slug>/spec.md        │                     docs/adr/NNNN-*.md
     .changes/<slug>/refs/          │                      (durable history)
     .changes/<slug>/tasks.md ──────┘
       (disposable — clean up before merge)

Legacy migration / rebuild:
  transmute ──▶ align ──▶ spec ──▶ [slice] ──▶ implement ──▶ change-review ──▶ [adr]

Other entry points:
  change-review  (first review or follow-up on a local diff, branch, or commit range)
  pr-review      (GitHub.com PR by URL, OWNER/REPO#N, number, or current branch)
  rethink        (first-principles audit of existing code ──▶ direct follow-up or align ──▶ ...)
```

### Workspace Conventions

- **`.changes/<slug>/`** — Disposable working folder for an active change (`spec.md`, optional `tasks.md`, optional `refs/`). Kept in place through implementation, review, and ADR capture, then removed before merge.
- **`docs/adr/`** — Permanent, immutable architectural decision log (`NNNN-<kebab-slug>.md`) in MADR format. `implement` and `rethink` read accepted ADRs as constraints. Pass relevant ADRs to `change-review` as review constraints. Supersede accepted decisions with new records.

## Installation

### Using the `skills` CLI

Install all skills globally or into the current project via [`skills.sh`](https://skills.sh):

```bash
# Install all skills
npx skills add rlandgrebe/skills

# Install globally for your user
npx skills add rlandgrebe/skills -g

# Install both review skills
npx skills add rlandgrebe/skills --skill change-review --skill pr-review
```

### Review requirements

- Both skills need fresh, independent subagents for discovery and verification. If the agent cannot ensure isolation, the review is `INCONCLUSIVE`.
- `change-review` replaces `review` and requires a change to compare. Its optional [Git inventory helper](./change-review/scripts/scope.py) uses Python 3.
- `pr-review` requires `change-review`, Python 3.11+, a recent Git version, a POSIX environment, and HTTPS access to GitHub.com. Public PRs can use anonymous access. Private PRs and PRs with more than 250 commits require an authenticated [GitHub CLI](https://cli.github.com/). See [access and recovery](./pr-review/references/recovery.md).

### Manual Installation

Clone the repository and symlink or copy the skill directories you want into your agent's skills directory (for example `~/.agents/skills/`, `~/.claude/skills/`, or a project-local `.agents/skills/`):

```bash
git clone https://github.com/rlandgrebe/skills.git
mkdir -p ~/.agents/skills
ln -s "$PWD/skills/change-review" ~/.agents/skills/change-review
ln -s "$PWD/skills/pr-review" ~/.agents/skills/pr-review
```

## License

MIT — see [LICENSE](./LICENSE).

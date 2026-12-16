# skills

A small, composable collection of [Agent Skills](https://agentskills.io) for software engineering with coding agents — covering alignment, specification, work slicing, implementation, architectural decision records, high-signal code/PR review, first-principles architectural audits, and clean-room legacy migration.

## Design Philosophy

- **Single responsibility with explicit stops.** Each skill owns one phase and stops cleanly when done instead of drifting into the next step.
- **High signal, zero filler.** Dense instructions with no boilerplate templates or forced rituals; *"no actionable findings"* is explicitly treated as a valid outcome.
- **Grounded in reality.** Decisions, reviews, and simplification proposals are verified against actual code, callers, tests, installed dependency versions, and existing ADRs.
- **Agent-agnostic and adaptive.** Follows the standard `SKILL.md` format (works with Claude Code, Codex, Antigravity, Cursor, OpenCode, etc.) and adapts gracefully whether subagents or forge CLIs are available.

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
| [`review`](./review/SKILL.md) | High-signal, read-only code review of local changes (diffs, branches, commits) or existing code (files, modules, subsystems), scaling cleanly to large scopes with falsification against real code. | Report with continuous `#1`, `#2`… findings (`Must-Fix` / `Should-Fix`) & merge verdict for changes |
| [`pr-review`](./pr-review/SKILL.md) | Wraps `review` for pull requests with forge CLI/MCP/git context intake, existing-thread deduplication, non-mutating inspection, and opt-in comment posting. | Local report; optional draft or submitted PR review |
| [`rethink`](./rethink/SKILL.md) | Read-only, first-principles architectural and simplification audit to uncover bold redesigns, native framework replacements, and high-leverage deletions — verified against Chesterton's Fence. | Report with continuous `#1`, `#2`… proposals |
| [`transmute`](./transmute/SKILL.md) | Read-only clean-room deconstruction and first-principles redesign brief for migrating legacy pages, modules, or whole apps into a target stack — separating behavioral core, drop/replace triage, and target-idiomatic redesign before `align`. | Capability map or clean-room brief with `#1`, `#2`… decisions |

## How They Fit Together

Every skill works standalone, and the delivery skills compose cleanly depending on the size of the change:

```text
Small change:
  align ──▶ implement ──▶ review

Larger / multi-session change:
  align ──▶ spec ──▶ [slice] ──▶ implement ──▶ review ──▶ [adr]
             │         │            │                       │
             ▼         ▼            │                       ▼
     .changes/<slug>/spec.md        │              docs/adr/NNNN-*.md
     .changes/<slug>/refs/          │               (durable history)
     .changes/<slug>/tasks.md ──────┘
       (disposable — clean up before merge)

Legacy migration / rebuild:
  transmute ──▶ align ──▶ spec ──▶ [slice] ──▶ implement ──▶ review ──▶ [adr]

Standalone:
  review     (defect, test-gap & structural review of existing files/modules)
  pr-review  (wraps `review` for pull requests)
  rethink    (first-principles in-place audit ──▶ direct follow-up or align ──▶ ...)
```

### Workspace Conventions

- **`.changes/<slug>/`** — Disposable working folder for an active change (`spec.md`, optional `tasks.md`, optional `refs/`). Kept in place through implementation, review, and ADR capture, then removed before merge.
- **`docs/adr/`** — Permanent, immutable architectural decision log (`NNNN-<kebab-slug>.md`) in MADR format. Accepted ADRs are read as real constraints by `implement`, `review`, and `rethink`, and replaced only by superseding rather than rewriting.

## Installation

### Using the `skills` CLI

Install all skills globally or into the current project via [`skills.sh`](https://skills.sh):

```bash
# Install all skills
npx skills add rlandgrebe/skills

# Install globally for your user
npx skills add rlandgrebe/skills -g

# Install specific skills
npx skills add rlandgrebe/skills --skill align --skill review
```

> **Note:** `pr-review` wraps `review`, so install both if adding skills selectively.

### Manual Installation

Clone the repository and symlink or copy the skill directories you want into your agent's skills directory (for example `~/.agents/skills/`, `~/.claude/skills/`, or a project-local `.agents/skills/`):

```bash
git clone https://github.com/rlandgrebe/skills.git
ln -s "$PWD/skills/align" ~/.agents/skills/align
```

## License

MIT — see [LICENSE](./LICENSE).

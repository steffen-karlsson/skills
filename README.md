# Agent Skills

A personal collection of agent skills, following the [Agent Skills specification](https://agentskills.io/specification). Each top-level directory is one skill with a `SKILL.md`.

Works with any spec-compatible agent (pi, Claude Code, Codex, …).

## Skills

| Skill | Description |
|---|---|
| [`address-pr-comments`](address-pr-comments/) | Work through unresolved review threads on a GitHub PR: evaluate each comment, fix what's warranted, reply, resolve. |
| [`analyse-code`](analyse-code/) | Run the project's own linters, formatters (check mode), and audits by discovering commands from build files, hook configs, CI workflows, and tool configs. Reports findings without fixing; says so when nothing relevant is defined. |
| [`deduplicate-code`](deduplicate-code/) | Find reimplementations and near-miss copies across the whole codebase with jscpd's structural and embedding passes, then triage clusters as same-purpose, intentional, or false. Generated code always excluded. Reports only, never refactors. |
| [`delete-comments`](delete-comments/) | Audit every code comment, delete tautologies/history/stale comments, prepare tickets for hacks behind excuse comments (asking where to track them), and preserve real decisions as ADRs. |
| [`ready`](ready/) | Take work-in-progress to an open PR — feature branch, review and fix, analyse and fix, comment cleanup, focused commits, sync with main, PR creation. Composes the other skills. |
| [`review-code`](review-code/) | Review a PR, diff, or codebase against engineering principles (constants, DRY, DDD, SRP, KISS, approved deps, naming, error handling, …) with severity-tagged findings and prioritized todo output — console table for your own changes, `REVIEW.md` for full codebases, grouped comment on others' PRs. Comment findings delegate to delete-comments. |
| [`suggest-commit-title`](suggest-commit-title/) | Suggest a Conventional Commits title (and optional body) for staged changes, adapting to the repo's own templates, types, and scopes. |
| [`suggest-pr-title`](suggest-pr-title/) | Suggest a PR title (and optional description) for the current branch, following Conventional Commits with a scope and the repo's own templates and history. |
| [`sync-main`](sync-main/) | Rebase the current branch onto the latest default branch, resolve conflicts conservatively, and force-push-with-lease to update its PR. |

## Install

Skills are never copied — each skill directory is symlinked into the agent's discovery path so edits in this repo are picked up everywhere immediately.

```bash
REPO=~/Development/skills

# Agent Skills spec location (pi and other spec-compatible agents)
mkdir -p ~/.agents/skills
for skill in "$REPO"/*/; do
  ln -s "$skill" ~/.agents/skills/"$(basename "$skill")"
done

# Claude Code
mkdir -p ~/.claude/skills
for skill in "$REPO"/*/; do
  ln -s "$skill" ~/.claude/skills/"$(basename "$skill")"
done
```

Reload the agent (pi: `/reload` in-session, or restart) to pick up changes.

### Notes

- **pi** also discovers `~/.agents/skills/` automatically, or you can point its `skills` setting directly at this repo instead of symlinking.
- **Project-level use**: any repo can vendor skills in `.agents/skills/` — pi discovers that from the working directory upwards. A symlink `ln -s ~/Development/skills/.agents/skills .agents` inside a project works too.

## Adding a skill

1. Create `<skill-name>/SKILL.md` with `name` and `description` frontmatter.
2. The `description` is what models use to decide when to load the skill — say what it does **and** when to use it.
3. `name` must match the directory name (lowercase, hyphens, no leading/trailing/consecutive hyphens).
4. Re-run the install loop above for the new skill, and add it to the table above.

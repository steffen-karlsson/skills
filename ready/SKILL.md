---
name: ready
description: Take the current work-in-progress all the way to an open PR — create or reuse a feature branch with an appropriate name, review and fix the code, run and fix the project's analysis findings, clean up comments, split the changes into focused commits with suggested titles, sync with the default branch, and open the PR. Composes the review-code, analyse-code, delete-comments, suggest-pr-title, suggest-commit-title, and sync-main skills. Use when asked to make changes ready, finish up, or prep work for a pull request.
---

# Ready

Take the current work-in-progress and turn it into an open, reviewable PR. Each step delegates to another skill instead of reimplementing it.

## Requirements

The skills this one composes must be available: `suggest-pr-title`, `review-code`, `analyse-code`, `delete-comments`, `suggest-commit-title`, `sync-main`. If any is missing, stop and report which one — don't improvise its behavior.

## Ground rules

- **Commit nothing until step 6.** Every review pass must see the complete working state; commits made piecemeal would hide changes from the later passes.
- **One ask, batched.** The sub-skills each have questions (tickets, ADR home, network audits). Collect them and put them to the user together, once, rather than interrupting after every step.
- **Don't invent facts.** Report what actually ran and what it found; never claim checks passed without the runs to show for it.
- **Stop, don't stall silently.** If a step fails or a fix can't be made, stop at the failure point, report the state, and ask. Never leave a half-ready branch.
- **Match the repo.** Branch naming, PR templates, and commit conventions of the repo win over defaults.

## Flow

### 0. Preflight

- Must be a git repository; detect the base/default branch, don't assume `main`.
- Is there anything to ready? A dirty working tree, or commits on the branch beyond the base. If neither, stop: nothing to ship.
- If untracked files exist, confirm with the user that they're meant to ship (or should be gitignored).

### 1. Branch

- If on the default branch: read the current changes and name the branch yourself from what the diff does — a descriptive kebab-case name (e.g. `fix-rate-limit-password-reset`). Create and switch to the branch, carrying the working changes over. **Do not invoke `suggest-pr-title` here** — its prerequisite (commits beyond the base) isn't met yet with uncommitted work, so it would rightly stop; and a branch name is a one-line description, not a Conventional Commits title.
- If already on a feature branch: keep it. If it already has an open PR, note that for step 8.
- The PR title is generated later, by `suggest-pr-title` at step 8, once the branch has commits and the changes are final.

### 2. Review and fix

Run `review-code` on the changes. For this skill the scope is always "my change", so it reports a prioritized todo table.

- Fix every actionable finding, in criticality order. Findings the review explicitly marks as pure preference may be skipped — say which and why in the final report.
- Comment findings: leave them. `delete-comments` in step 4 owns all comment handling.

### 3. Analyse and fix

Run `analyse-code` on the changes.

- It is read-only as an analyzer; this skill authorizes fixing **after** it reports. Fix every finding it reported: formatting findings by applying the format, lint findings by fixing the code.
- Relay its collected ask (network-dependent audits like `cargo audit`, test-including targets) to the user — batched with any open questions from step 2. If the user approves, run those tools and fix their findings too.

### 4. Comments

Run `delete-comments` on the changed files.

- Relay its questions (tracker for excuse tickets, ADR home for decision records) in the same batched ask.

### 5. Verify

Run the repo's quick checks (build, lint, tests — whatever the repo defines). If broken: fix and re-run. If unfixable, stop and report.

### 6. Commits

- List all changed files — added, modified, and deleted (`git status --porcelain`).
- Split into **reasonably sized** commits:
  - A commit addresses **one problem or one cohesive change**. A change spanning multiple concerns is split into multiple commits.
  - Typical split points: the feature/fix itself; its tests; comment cleanup; dependency/config changes — but only when they are genuinely separate concerns. A three-line fix plus its test is one commit, not two.
- For each commit: stage exactly its files or hunks (`git add <files>`, `git add -p` for hunk-level splits), run `suggest-commit-title` on that staged set, and commit with the result.
- Nothing is pushed yet.

### 7. Sync

Run `sync-main`. The tree is clean by now — everything is committed. It rebases onto the base branch and pushes with `--force-with-lease`.

### 8. PR

- Run `suggest-pr-title` on the finished branch for the final title and, if the user wants one, the body. Only now is its prerequisite met — commits beyond the base exist and the diff is final.
- If the branch has no PR: create it with `gh pr create --title "<title>"` (body via heredoc if generated). Report the URL.
- If a PR already exists: `sync-main` has already pushed; report it, and offer to update its title/body if the generated ones differ meaningfully.

## Report

Summarize at the end:

- Branch name, commits created (with titles), and file counts (added/modified/deleted)
- Findings fixed per pass — review, analysis, comments
- Anything skipped, and why
- Sync result (commits pulled in, conflicts resolved, if any)
- PR URL

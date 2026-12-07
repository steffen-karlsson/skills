---
name: sync-main
description: Update the current branch with the latest origin/main (or the repo's default branch) via rebase, resolve conflicts conservatively, run quick checks, and force-push-with-lease to keep its PR up to date. Use when asked to sync a branch with main, rebase onto main, or update a PR with the latest main.
---

# Sync Main

Update the current branch with the latest `origin/main` and keep its PR up to date.

## Workflow

1. **Preflight**
   - Confirm the working directory is a git repository (`git rev-parse --is-inside-work-tree`).
   - Run `git status --porcelain`. If there are uncommitted changes (staged, unstaged, or untracked), **stop and report them to the user**. Ask whether to stash, commit, or abort. Never rebase on a dirty tree without the user's consent.
   - Record the current branch name (`git branch --show-current`).

2. **Fetch**
   - Run `git fetch origin`.
   - If `origin/main` does not exist (e.g. the default branch is `master` or something else), detect the real default with `git symbolic-ref refs/remotes/origin/HEAD` (offline, if configured) or `git remote show origin` (needs network), and use that branch instead. Report which branch you used.
   - If the current branch **is** the default branch, just fast-forward it (`git rebase origin/main` or `git merge --ff-only origin/main`) and stop — there is no PR to push.

3. **Check the branch's relationship to main**
   - Run `git log --oneline HEAD..origin/main` (incoming commits) and `git log --oneline origin/main..HEAD` (outgoing commits).
   - If there are no incoming commits, nothing to do: report that the branch is already up to date and skip to step 5 (PR check).
   - If the branch has no commits of its own (no outgoing commits), fast-forward with `git rebase origin/main` and continue.

4. **Rebase**
   - Run `git rebase origin/main`.
   - **If the rebase succeeds cleanly**, continue.
   - **If conflicts occur** (`git status --porcelain` shows `UU`, `AA`, `DD`, etc.):
     1. Stop and inspect each conflicted file (`git diff --name-only --diff-filter=U`).
     2. Read the conflicted regions and understand both sides: incoming `origin/main` changes and this branch's changes.
     3. Resolve conflicts conservatively:
        - Preserve the **intent of both sides** where they are compatible.
        - Prefer the branch's changes for feature-specific code, and origin/main's changes for shared/infrastructure code the branch didn't touch.
        - If a resolution is ambiguous or touches logic you can't confidently reconcile (lockfiles, generated code, migrations, deleted-then-modified files), **stop and ask the user** rather than guessing.
     4. Stage resolved files with `git add`, then continue with `git rebase --continue`.
     5. If a commit becomes empty after resolution, use `git rebase --continue` and let git drop or keep it per its prompt (`git rebase --skip` if the commit's changes fully exist in main).
   - **Never** abort a rebase without telling the user. If something goes wrong mid-rebase and you cannot proceed, report the state (`git status`, the failing commit) and ask before running `git rebase --abort`.

5. **Verify after rebase**
   - Run the repository's checks if they are quick and known (e.g. typecheck, lint, unit tests). Check for a task runner config (Makefile, package.json scripts, justfile) to discover them.
   - If checks fail, report the failures to the user — do not silently push a broken branch.

6. **Find the PR**
   - Check for an open PR for the current branch: `gh pr view --json number,title,url,state 2>/dev/null` (or `gh pr list --head <branch>`).
   - If `gh` is unavailable or there is no PR, skip to step 8 and just push the branch normally.

7. **Push to the PR**
   - Because a rebase rewrites history, push with: `git push --force-with-lease origin <branch>`.
   - Always use `--force-with-lease`, never plain `--force`, so a concurrent remote update is not clobbered.
   - If the push is rejected because the remote branch moved since your fetch, run `git fetch origin` and **stop and ask the user** — never retry with plain `--force`.
   - Report the PR URL after pushing. Note that CI will re-run on the new commits.

8. **Report**
   - Summarize: commits pulled in from main, conflicts resolved (with files), whether the resolution involved any judgment calls, check results, and the push/PR outcome.

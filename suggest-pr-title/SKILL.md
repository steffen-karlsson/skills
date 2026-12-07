---
name: suggest-pr-title
description: Suggest a PR title (and optionally the description) for the current branch, following Conventional Commits with a scope and the repo's own templates and history. Use when asked to suggest or write a PR title, or before opening a PR.

---

# Suggest PR Title

Look at what the branch actually changes and suggest a PR title for it. Suggest — do not open the PR unless the user says to.

## Ground rules

These govern everything below:

- **Say what the reader can't see.** Code shows *what*; PRs exist for *why* — constraints, trade-offs, risk. If a sentence only restates the diff, delete it.
- **Match the repo before your own taste.** Check templates, the PR history, and CONTRIBUTING first. Local convention beats every default in this skill.
- **Scale length to substance.** A small fix gets a two-sentence PR. Length is earned by non-obvious reasoning, not by effort spent — don't pad a small change to look substantial.
- **No filler vocabulary.** Avoid: robust, seamless, comprehensive, leverage, utilize, enhance, streamline, elegant, crucial, ensure that, in order to, it's worth noting, this function/commit/PR. Avoid emoji and decorative headings unless the repo already uses them.
- **History belongs in git, not in code.** The PR is a fine place for reasoning about the change — but never narrate mechanics ("updated X", "previously Y") when a constraint or trade-off can be stated instead.
- **Don't talk to the requester through artifacts.** No "This PR…", no closing summaries like "Overall, this PR significantly improves…", no "as requested".
- **Don't invent facts.** Never claim "all tests pass" or "no performance impact" unless verified. Only claim what you actually ran. Never invent issue numbers.

## Prerequisite: a branch with something in it

- The repo must have at least one commit: `git rev-parse --verify --quiet HEAD >/dev/null 2>&1 && echo ok || echo "no commits"`. If not (or not a git repo), stop and tell the user.
- The branch must have at least one commit that isn't on the base branch: `git rev-list --count <base>..HEAD` (detect the base — usually `main` or `master` — don't assume). If that prints `0`, stop and tell the user there's nothing to describe yet.

## Workflow

1. **Look for PR templates.** GitHub matches these names case-insensitively, so check lowercase variants too:

   ```bash
   ls .github/PULL_REQUEST_TEMPLATE.md .github/pull_request_template.md \
      .github/PULL_REQUEST_TEMPLATE/ PULL_REQUEST.md PULL_REQUEST_TEMPLATE.md \
      docs/PULL_REQUEST_TEMPLATE.md docs/pull_request_template.md 2>/dev/null
   ```

   If a template exists, it is authoritative for title format and body structure. If there are several templates in `PULL_REQUEST_TEMPLATE/`, pick the one matching the change type. Fill in its sections and **delete the ones that don't apply** instead of writing "N/A" in each.

2. **Read the whole branch, not the last commit**: `git diff <base>...HEAD` and `git log <base>..HEAD --oneline`.
3. **Split before squeezing.** If the branch mixes unrelated changes (different packages for different reasons, a refactor plus a feature), suggest splitting into separate PRs before describing it as one.

## Title

Conventional Commits with a scope — many repos squash-merge, so the PR title becomes the permanent commit subject on the main branch:

```
<type>(<scope>): <description>
<type>(<scope>)!: <description>    # breaking change
<type>!: <description>             # breaking change with no single scope
```

- **Types:** `feat` (new behavior), `fix` (bug fix), `perf`, `refactor` (no behavior change), `docs`, `test`, `build` (build system, dependencies), `ci`, `style` (formatting only), `chore`, `revert`. Use only types the repo already uses if its history or template restricts them.
- **Description:** imperative mood, lowercase first word unless the repo capitalizes, no trailing period. The whole title, type and scope included, stays within 72 characters.
- **Breaking changes:** mark with `!` immediately before the colon — works with any type (`feat!`, `fix!`, `refactor!`), not only `feat`. Use the scope-less `feat!: …` form **only** when the break isn't tied to one package (runtime requirement, repo-wide config format, a CLI renamed everywhere) — it's the one exception to always including a scope. The body must then have a "Breaking changes" section saying what breaks and how to migrate; if the repo squash-merges, make sure that text ends up as a `BREAKING CHANGE:` footer, since changelog tooling often only reads the footer.
- **One-commit PRs:** the title can match the commit subject exactly.
- **Multi-commit PRs:** the title describes the overall outcome, not the last commit. Use the type of the most significant change — a PR with a `feat` commit plus `test` and `refactor` commits is `feat`.

### Choosing the scope

Unless the repository defines its scopes (PR template, CONTRIBUTING, commitlint, a CI title check, or consistent history usage — those win), the scope is the **unit of code organization that changed, not the file name**:

| Ecosystem | is the… | Example |
|---|---|---|
| Rust | crate name (from its `Cargo.toml`) | `fix(parser): …` for `crates/parser/src/lexer.rs` |
| JS/TS monorepo | workspace package name, without the npm org | `feat(ui): …` for `@acme/ui` |
| JS/TS single package | top-level module directory under `src/` | `fix(auth): …` for `src/auth/session.ts` |
| Go | package (directory) name | `fix(httpclient): …` for `internal/httpclient/retry.go` |
| Python | package or subpackage | `feat(billing): …` for `app/billing/invoices.py` |
| Java/Kotlin | Gradle/Maven module, or the package's last meaningful segment in a single-module project | `fix(payments-core): …` |
| .NET | project name (`.csproj`) | `fix(Api): …` |
| Elixir umbrella / Ruby multi-gem | app or gem name | `feat(notifier): …` |

Non-code changes use the area they touch: `ci(github-actions)`, `build(deps)`, `docs(readme)`.

**Flat repositories** (all source files at the root, no packages or modules) are the exception: there the file's stem is the scope, e.g. `fix(cli): …` for `cli.py`.

**Changes across several packages:** first ask whether the PR should be split. If it's genuinely one change, use the package where the change originates (usually the one others adapt to), or the nearest shared parent. Only use a comma-separated list (`fix(api,web): …`) if the repo already does.

## Body (secondary output — only if the user asks for the description, or a template requires it)

Scale to the change. Without a template, use only the sections that have content:

```markdown
<1–3 sentences: what changes and why. Link the issue.>

## How to test
<Concrete steps or the command to run. Only claim what you ran.>

## Breaking changes
<Only for `!` PRs: what breaks and what users or callers must do.>

## Notes for reviewers
<Risky areas, decisions worth a second opinion, follow-ups, rollout or migration steps. Omit if none.>
```

Add screenshots or before/after output for UI or CLI changes. If the repo squash-merges, keep the first paragraph readable as a commit message — it usually becomes one.

## Output

Present the suggested title (and body, if requested) ready to paste. If there's a genuine close call — say, between `feat` and `fix`, or between two scopes — offer up to two alternatives with a one-line reason and say which you'd pick. Otherwise give one suggestion.

Then stop. If the user asks to open the PR, use `gh pr create --title "<title>"` with the body (heredoc for multiline), and report the PR URL.

## Avoid

- "This PR…" openers and closing summaries
- A changelog of every file touched; reviewers can see the diff
- File names as the title scope in a repo that has packages (`fix(session.ts): …`)
- A title that only describes the last commit on the branch
- Empty or boilerplate sections ("Breaking changes: None", "Additional context: N/A")
- Unverified claims ("all tests pass", "no performance impact")

## Example

Title: `fix(auth): rate-limit password reset emails`

```markdown
Rate-limit password reset emails to 3 per hour per account. Fixes #911,
where a scripted loop sent ~4k emails to one user.

## How to test
`pytest tests/auth/test_reset.py`, or request a reset 4 times in a row
locally; the 4th returns 429.

## Notes for reviewers
Counter lives in Redis with a 1h TTL. If Redis is down we fail open
(allow the email) to avoid locking users out; open to pushback on that.
```

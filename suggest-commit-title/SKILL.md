---
name: suggest-commit-title
description: Suggest a commit title (and optional body) for staged changes, following Conventional Commits with a scope and adapting to the repo's own templates, types, and scopes. Use when asked to suggest, write, or improve a commit message or title before committing.
---

# Suggest Commit Title

Look at what is actually being committed and suggest a commit message for it. Suggest — do not commit unless the user says to.

## Ground rules

These govern everything below:

- **Say what the reader can't see.** Code shows *what*; commits exist for *why* — constraints, trade-offs, risk. If a sentence only restates the diff, delete it.
- **Match the repo before your own taste.** Check existing commits, templates, and CONTRIBUTING first. Local convention beats every default in this skill.
- **Scale length to substance.** A one-line fix gets a one-line commit and no body. Length is earned by non-obvious reasoning, not by effort spent.
- **No filler vocabulary.** Avoid: robust, seamless, comprehensive, leverage, utilize, enhance, streamline, elegant, crucial, ensure that, in order to, it's worth noting, this function/commit/PR. Avoid emoji unless the repo already uses them (gitmoji repos excepted).
- **History belongs in git, not in code.** Commits are exactly where "updated to…", "previously…", "fixed bug where…" belong — put reasoning there, never in code comments.
- **Don't talk to the requester through artifacts.** No "as requested", "per your instructions", "here we…", "let's…" in the commit message.
- **Don't invent facts.** Never claim tests were run, performance improved, or a bug was caused by X unless verified. Use "Untested" or leave it out. Never invent issue numbers.

## Workflow

1. **Look at what's actually being committed**: `git diff --staged` (and `git status` for untracked files). If nothing is staged, say so and ask what to include rather than guessing from unstaged work.
2. **Check for repo-defined subject rules** — PR templates, CONTRIBUTING, commitlint config. GitHub template matching is case-insensitive, so check lowercase variants too:

   ```bash
   ls .github/PULL_REQUEST_TEMPLATE.md .github/pull_request_template.md \
      .github/PULL_REQUEST_TEMPLATE/ PULL_REQUEST.md PULL_REQUEST_TEMPLATE.md \
      docs/PULL_REQUEST_TEMPLATE.md docs/pull_request_template.md 2>/dev/null
   ```

   If a template exists, its types, scope names, ticket format, casing, and example shapes are authoritative and override everything below.

3. **Learn the house style**: `git log --oneline -20`. Note the types and scopes already in use, ticket IDs, and whether bodies are common. Use only types the repo already uses if its log or template restricts them.
4. **Split before squeezing.** If the staged diff contains unrelated changes, suggest splitting into separate commits first — one message per change — and offer a per-part breakdown.
5. **Compose the subject.** Conventional Commits with a scope:

   ```
   <type>(<scope>): <description>
   ```

   - **Types:** `feat` (new behavior), `fix` (bug fix), `perf`, `refactor` (no behavior change), `docs`, `test`, `build` (build system, dependencies), `ci`, `style` (formatting only), `chore`, `revert`.
   - **Breaking changes:** `!` before the colon (`feat(api)!: drop v1 endpoints`) plus a `BREAKING CHANGE:` footer explaining what users must do.
   - **Description:** imperative mood, lowercase first word unless the repo capitalizes, no trailing period. The whole subject — type and scope included — stays within 72 characters.
   - It describes the change, not the files: `fix(payments): prevent double charge on webhook retry`, not `fix(session.ts): update code`.

6. **Choose the scope** — the unit of code organization that changed, not the file name, unless the repo defines its own scopes (template, CONTRIBUTING, commitlint, or consistent `git log` usage — those win):

   | Ecosystem | Scope is the… | Example |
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

   **Changes across several packages:** first ask whether it should be several commits. If it's genuinely one change, use the package where the change originates (usually the one others adapt to), or the nearest shared parent. Only use a comma-separated list (`fix(api,web): …`) if the repo already does.

7. **Add a body only when the subject can't say it all.** Skip the body for typo fixes, dependency bumps, renames. Write one when the *why* isn't obvious from the diff: the bug's root cause, the user-visible effect, a rejected alternative, a migration step, or a follow-up needed. Wrap at 72 characters. Never restate the subject in the first line of the body, and never mirror the diff file-by-file.
8. **Trailers only if real**: `Fixes #123` only for an issue you've actually seen, `Co-authored-by` and generated-with lines only if the user or repo config asks. Never invent.

## Output

Present the suggested message in a code block, ready to paste or use with `git commit` (heredoc form if there's a body). If there's a genuine close call — say, between `fix` and `feat` — offer up to two alternatives with a one-line reason, and say which you'd pick and why. Otherwise give one suggestion.

Then stop. If the user asks to commit, use the message as agreed, and report the resulting commit hash.

## Slop to avoid

- "This commit…", "In this commit we…"
- File names as scope in a repo that has packages (`fix(session.ts): …`)
- File-by-file bullet lists that mirror the diff (`- Updated foo.py`, `- Modified bar.ts`)
- Vague value words: improve, enhance, "refactor code for better readability", various fixes, clean up
- Claims you didn't verify: "improves performance", "fully tested"
- Emoji or headings in commit messages, unless the repo uses gitmoji
- Restating the subject in the first line of the body

## Examples

```
fix(payments): prevent double charge on webhook retry

Stripe retries webhooks on 5xx, and our handler wasn't idempotent: a
timeout after the charge was recorded produced a second charge on
retry. Store the event ID and skip events already processed.

Fixes #482
```

```
build(deps): bump lodash to 4.17.21
```

Bad, for contrast — note every rule it breaks (vague verb, filler vocabulary, talks-to-reader, diff mirror, emoji, invented claims):

```
Updated search.ts to enhance search functionality ✨

This commit makes several improvements to the search feature:
- Updated search.ts
- Modified query.ts
- Added tests
This ensures a more robust and seamless search experience.
```

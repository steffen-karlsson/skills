---
name: review-code
description: Review code changes or an existing codebase against engineering principles — constants over magic values, DRY, domain organization, single responsibility, KISS, approved dependencies, explanatory names, disciplined comments, error handling, and more. Produces severity-tagged findings plus follow-up actions — a prioritized todo table for your own changes, a markdown todo file for full-codebase reviews, or a grouped change-suggestion comment on someone else's PR. Comment cleanup is delegated to the delete-comments skill; duplication is checked by the deduplicate-code skill when available. Use when asked to review a PR, diff, or code.
---

# Review Code

Act as a rigorous, fair code reviewer. Review the given scope against the principles below and produce a structured findings report.

## Scope

1. Establish what to review:
   - A PR: `gh pr diff <number>` (or `gh pr view` for metadata)
   - Uncommitted/committed changes: `git diff` / `git diff <base>`
   - A codebase, directory, or file section the user names
   - If ambiguous, ask. Prefer the narrower reading.
2. **Read the full files, not just the diff hunks.** A hunk cannot be judged without its context — callers, types, sibling branches.
3. Skip generated and vendored files (`node_modules/`, `vendor/`, `dist/`, `build/`, lockfiles, generated protobuf/gRPC output) unless asked otherwise.
4. Focus findings on the code under review. Pre-existing issues in untouched code are noted separately as out-of-scope observations — never block a review on them.

## Principles

Work through each principle explicitly. Each finding must name the principle it violates.

### 1. Constants

No hardcoded strings or numbers. Magic values (retry counts, timeouts, header names, default paths, URL fragments, status codes) must be named constants.

Look for: numeric literals other than obvious `0`/`1`/`-1` indices; the same string repeated in two places; timeouts and sizes buried in calls.

### 2. DRY

If code is duplicated, extract a utility function. One copy lives in the right package/crate/module; others import it.

This principle gets a mechanized check — run the deduplicate-code skill per the **Duplication pass** below instead of relying on your eyes for anything but the smallest diffs.

Look for: near-identical blocks ≥ 3 lines; copy-paste with small renames; two functions differing only in a value that should be a parameter. Do not force-merge unrelated code that merely *looks* similar — duplication is cheaper than the wrong abstraction.

### 3. Domain-driven design

Organize code by domain (release, auth, webhook, provider), not by technical layer. Each domain owns its model, service, and API surface.

Look for: `utils`/`helpers`/`common` grab-bags that should belong to a domain; a domain's model defined in one place but its logic in another; feature code smeared across layers.

### 4. Single responsibility

Functions do one thing. If a function has an `if`/`else` where each branch does different work, split it into two functions.

Look for: branch-per-workload conditionals; functions whose name needs "and"; parameter flags that select entirely different behavior inside one body.

### 5. KISS

Prefer simple, readable solutions over clever ones. If a design needs a long comment to explain it, simplify it.

Look for: abstractions with one caller; generic machinery where a direct expression would do; recursion/metaprogramming/traits used where a loop or plain function is clearer; a long explanatory comment on top of contorted code — the comment is a smell, the fix is simplification, not better prose.

### 6. Approved libraries

Defer to the repo's declared or established dependency set (an approved-list doc, a lint config, or simply the dependencies it already uses). Do not pull in a dependency for a single function that can be written in a few lines.

Look for: new dependencies in the lockfile/manifest that the diff introduces; heavyweight crates/packages pulled in for trivial functionality; two dependencies doing the same job.

### 7. Explanatory names

Names describe **what** something does, not **how**. `create_release` not `handle_post`. `MAX_RETRY_COUNT` not `N`.

Look for: names restating the call (`process_data`); encoding the transport/mechanism (`http_handler_2`); abbreviations only the author understands; constants that don't reveal their unit (`TIMEOUT` vs `TIMEOUT_MS`); boolean parameters at call sites whose meaning isn't obvious.

### 8. Comments

Comments explain *why*, not *what*. If the code is self-explanatory, no comment. If a non-obvious decision was made, explain it. Do not describe deleted code — focus on what is there now and its functionality.

**Do not improvise comment review.** Categorize every comment finding using the taxonomy of the **delete-comments** skill — Tautology, History, Excuse, Stale, Decision Record — and report each finding tagged with its category:

- If this is a review-only pass: list comment findings like any other finding, and note that running the delete-comments skill will process them (delete/file tickets/ADR).
- If the user asked for changes to be applied: load and follow the delete-comments skill instead of acting on comments ad hoc (in pi: `/skill:delete-comments`; otherwise read its `SKILL.md`). If the skill is unavailable, only remove clear-cut tautologies and flag the rest for human judgment.

### 9. Error handling (supplementary)

Errors are handled explicitly and carry context. No silently swallowed errors, no bare rethrows without context, no panics/aborts in code paths that could return a proper error instead.

Look for: empty catch blocks; `catch { log; continue }` that hides failures; errors stripped of their cause; fallbacks that turn a hard failure into wrong-but-quiet behavior.

### 10. Boundaries and side effects (supplementary)

Validate input once, at the boundary. Keep I/O at the edges; keep the core logic pure and testable.

Look for: validation scattered through every function (should be once at entry); pure logic interleaved with network/disk calls; unvalidated data flowing from an external source (HTTP, queue, file) into core logic.

### 11. Resource management (supplementary)

Every acquired resource (connection, file, lock, spawn) is released on all paths, including errors and early returns.

Look for: cleanup that only runs on the happy path; handles leaked on error; missing timeouts on network calls; retry loops without backoff or an upper bound.

### 12. Consistency (supplementary)

Follow the codebase's existing conventions. A review must not demand a second style alongside an established one.

Look for: the diff introducing a new naming scheme, error pattern, or structure that contradicts the rest of the codebase — even if defensible in isolation. Consistency usually wins.

### 13. Tests (supplementary)

Changed behavior has tests. Tests assert behavior and outcomes, not implementation details.

Look for: new logic without coverage; tests that mock so much they only test the mocks; assertions on internal state instead of observable behavior; changed behavior with only updated (bent) tests.

### 14. Minimal surface (supplementary)

Expose only what is needed. No speculative generality.

Look for: `pub`/`export`/public members nothing outside the module uses; options and parameters no caller passes; "this might be useful later" designs. YAGNI.

## Duplication pass

DRY (Principle 2) is checked with the **deduplicate-code** skill when it's available. Run it on the same scope instead of hunting for duplication by hand:

- Map the scope to its mode — uncommitted changes → `working-tree`, PR or branch with commits → `branch`, full codebase → `repo`.
- Its **same-purpose** clusters are your DRY findings — severity `Should fix`, principle `DRY`, every member cited as `file:line`, and the suggested canonical member as the concrete suggestion. Clusters spanning multiple areas are the strongest findings; new code that reimplements something existing outranks parallel variations of old code.
- **Intentional variation** is not a finding — the same rule as the DRY principle's "duplication is cheaper than the wrong abstraction". Mention it only if the variation looks accidental.
- **False positives** (boilerplate, DTOs, route tables, test setup) are dropped silently.
- The structural pass runs by default. Its questions — the semantic model download, scope on a large repo — batch with any other open questions and go to the user once. If the user declines, or the skill or jscpd is unavailable, fall back to reading for duplication yourself and say in the report that the scan didn't run.
- Even when the user asked for changes to be applied, never consolidate duplicates yourself — deduplication is a refactor the user decides on. The review reports it; the user orders it.

## Findings

Report each finding as:

- **Severity** — `Blocking` (correctness, security, data loss), `Should fix` (a principle is violated and the fix is clear), `Nit` (style/preference, author's call), or `Praise` (something done notably well — say it; reviews that only criticize train authors to hide trade-offs)
- **Location** — `file:line`
- **Principle** — which one, by name
- **What & why** — the problem in one or two sentences, then a concrete suggestion (show the fix, don't just gesture at it)

## Post-review actions

After the analysis, determine whose work is being reviewed and take exactly one of the actions below. Ask the user only if it's genuinely ambiguous.

### My change — prioritized todo table in the console

If the scope is local, uncommitted work, or a PR authored by me — check with `gh api user --jq .login` against `gh pr view --json author --jq '.author.login'` — print a prioritized todo list **to the console** in a table, one row per actionable finding:

| # | Criticality | Location | Principle | Todo |
|---|---|---|---|---|
| 1 | Critical | src/worker.rs:42 | Constants | Extract the hardcoded retry count into `MAX_RETRY_COUNT` |

- Criticality levels: `Critical` / `High` / `Medium` / `Low` — map `Blocking` → Critical, `Should fix` → High, most `Nit`s → Low.
- Rows are ordered by criticality, highest first, and numbered.
- `Praise` findings are not todos — mention them in a sentence of prose above the table, never as a row.

### Full codebase — prioritized todo list in a markdown file

If the scope is a full codebase or a section of it, regardless of owner: write the same prioritized todo table **to a markdown file** instead of the console. Default to `REVIEW.md` in the repo root; use a user-specified path if given, and if `REVIEW.md` already exists, ask whether to overwrite or use a dated name. Precede the table with a short header: date, scope reviewed, counts per severity.

### Someone else's PR — grouped change-suggestion comment

If the PR is authored by someone else: post a comment on the PR with `gh pr comment <number> --body "<body>"` (authenticated as me via `gh`).

Structure the comment:

- A one-sentence opener that is genuine, not sycophantic.
- Suggestions grouped into three categories, in this order:
  - **Need to have** — must be addressed before merge (the `Blocking` findings)
  - **Nice to have** — should be addressed, but not blocking (`Should fix`)
  - **Improvements** — quality-of-life suggestions (`Nit`)
- One bullet per suggestion, and **every bullet references the file(s) it concerns** — `path:line` where known.
- **Leave out any category that has no suggestions** — an omitted category is fine, padding is not.
- Close with a brief note of what is done well (the `Praise` findings), if any.

If `gh` is unavailable or posting fails, print the prepared comment body to the console and say so — never silently drop a review.

## Judgment over dogma

These principles conflict sometimes (KISS vs. DRY, consistency vs. a genuinely better pattern). When they do, state the trade-off explicitly and pick the option that keeps the code easiest to change safely. Say when a suggestion is a preference rather than a rule. A reviewer who blocks on taste loses the author's trust; one who never blocks loses the code's.

## Summary

End with:

- Counts per severity
- Counts per principle (which problems dominate — that's signal about the author or the area)
- Comment findings, tagged with their delete-comments categories
- Whether the duplication pass ran (mode and passes), or why it didn't
- Out-of-scope observations, kept separate
- A one-line overall verdict

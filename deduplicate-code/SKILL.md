---
name: deduplicate-code
description: Find code that solves the same problem as other code in the repository — reimplementations, near-miss copies, and functions that do the same job written differently — using jscpd's structural and embedding-based passes instead of reading the codebase. Use after writing or before committing new code to check whether it already exists elsewhere, when reviewing a branch or large change for reimplemented logic, or when asked to find duplicate or similar code clusters across a whole codebase. Generated code is always excluded. Reports findings only; never refactors.
---

# Deduplicate Code

Agents only see the code around what they're working on, so in large or messy codebases they reimplement things that already exist elsewhere. Reading the whole repository to find these doesn't scale. This skill splits the work: **jscpd finds candidates across the entire codebase; you only read and judge the candidates.**

Never search for duplicates by reading files or grepping for similar names. If the tool can't cover something, say so in the report rather than filling the gap by hand.

## Ground rules

- **Match the repo.** The project's own jscpd setup wins: `generated.py` merges its `.jscpd.json` or `package.json` config, and if the project pins jscpd in CI or its dependencies, prefer that version and its flags. `jscpd:ignore-start`/`ignore-end` regions and `--skip-isolated` groups in existing usage express intent — respect it rather than reporting through it.
- **Don't invent facts.** Report only what jscpd emitted and what you read in the listed ranges. Never claim the codebase is duplication-free — state exactly what was scanned, with which passes, and what was left out.
- **One ask, batched.** The embedding-model download and the API choice are questions; collect any others (scope on a large repo, extra ignores) and put them to the user together.
- **Report only.** Findings, and a suggested canonical member, are output. Never refactor or edit anything to consolidate — wait for the user's answer.

## 1. Pick the scope

| Situation | Mode | What it reports |
|---|---|---|
| You just wrote code and haven't committed it | `working-tree` | Clones involving files changed in the working tree, compared with **every** file in the repo |
| A branch or PR is ready for review | `branch` | Clusters that gained a new clone on this branch, compared with the merge-base |
| Audit the whole codebase | `repo` | Every cluster in the scanned paths |

The mode is named `working-tree` — git's uncommitted state — not a `git worktree`.

All modes run from the repository root inside a git repository: `generated.py` relies on git for the tracked-file listing, `.gitignore`, and `linguist-generated` attributes. `working-tree` and `branch` additionally need at least one commit (`--changed` reads HEAD; `--baseline-from-ref` reads a ref). If the user hasn't said which scope they want, use `working-tree` when there are uncommitted changes, `branch` when the branch has commits of its own, and ask before running `repo` on a large codebase.

## 2. Check the tool

```bash
jscpd --version || ./node_modules/.bin/jscpd --version || npx --no jscpd --version
```

Version 5.4 or later is needed. If jscpd is missing or older, stop and ask the user before installing it (`npm i -D jscpd`, or `npm i -g jscpd`). Don't use plain `npx jscpd`, which installs it silently.

The semantic pass needs an embedding model. The default is 548 MB, downloaded once from huggingface.co with `jscpd --semantic-download`. **Ask before downloading.** If the user declines, offer a local embeddings API instead (for example Ollama, via `--semantic-url http://localhost:11434/v1`). Only send code to a remote API if the user explicitly agrees. If neither is possible, run the structural pass alone, and state in the report that semantic duplicates weren't checked.

## 3. Run the scan

Run from the repository root. Run `git status --porcelain` before and after, and confirm the tracked tree is unchanged. Reports go to `$OUT`, outside the repository; the semantic pass's vector cache lives in jscpd's cache directory, not the repo — but don't trust that promise, the before/after check is the guarantee.

```bash
SKILL_DIR=<this skill's folder>
OUT=$(mktemp -d)

# 1. Exclude generated files. This keeps the project's .jscpd.json or package.json "jscpd" settings.
python3 "$SKILL_DIR/scripts/generated.py" --config "$OUT/jscpd.json" [--ignore "**/vendor/**,**/fixtures/**"]

# 2. Scan. Pick one mode line; drop --semantic if the model isn't available.
# Detect the default branch instead of assuming main.
BASE=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||') \
  || BASE=$(git remote show origin 2>/dev/null | sed -n 's|.*HEAD branch: ||p')
J="jscpd -c $OUT/jscpd.json -r json -o $OUT --no-tips --no-colors --similarity --semantic"
$J --changed --baseline "$OUT/baseline.json" .                    # working-tree
$J --baseline-from-ref "$(git merge-base "origin/$BASE" HEAD)" . # branch
$J .                                                              # repo

# 3. Cluster. Add --new-only in branch mode.
python3 "$SKILL_DIR/scripts/cluster.py" "$OUT/jscpd-report.json"
```

`generated.py` prints how many generated files it excluded, and the paths to scan. Pass those paths in place of `.` when the project config sets its own `path`.

The passes:
- **`--similarity[=R]`** is the structural pass (Type-3). It finds functions with the same shape but different names and literals. The default ratio is 0.8; for an audit, 0.7 finds more reimplementations, along with more to triage.
- **`--semantic`** is the embedding pass (Type-4, experimental). It finds functions that do the same job written differently, including across languages, and is the pass that catches true reimplementations. Add `--semantic-scope same` to skip cross-language pairs.
- **Exact copies** are always reported, and that's deliberate. jscpd doesn't link functions an exact clone already connects, so filtering exact clones out with `--kind` would hide copy-pasted reimplementations.

Keep vendored code, fixtures, and migrations out with `--ignore` on `generated.py`, not on jscpd. jscpd's own `--ignore` replaces the config's ignore list, which would bring generated files back into the scan.

### Generated code is always excluded

Generated files are exempt from this skill. They aren't scanned, compared, or reported, and they're never offered as the "existing implementation" for new code. If generated output duplicates something, the fix belongs in the generator or its input.

`generated.py` excludes them before jscpd runs, so they can't take the place of a real pair. A file counts as generated when:
- `.gitattributes` marks it `linguist-generated`;
- its name or a folder on its path matches generator output, such as protobuf and gRPC files, `*.generated.*`, `*.g.dart`, `*.designer.cs`, minified bundles, snapshots, lock files, or `__generated__/`;
- a comment in its first 25 lines carries a generator marker (`Code generated … DO NOT EDIT`, `@generated`, `<auto-generated>`, `Generated by <tool>`);
- it's a minified `.js` or `.css` file.

On an unfamiliar repo, run `python3 "$SKILL_DIR/scripts/generated.py"` without `--config` once to list what will be excluded, and check that list for mistakes. Only skip the exclusion, by running jscpd without `-c`, if the user explicitly asks. Add patterns to `NAMES`, `DIRS`, or `MARKER` in `generated.py` for generators it doesn't recognize.

### Reading the output

jscpd reports pairs. `cluster.py` joins linked pairs into families, and ranks first the families that span different areas of the repo (the first two path components, adjustable with `--area-depth`). Those are the likeliest "it already existed somewhere else" cases. In branch mode, `--new-only` keeps the families that gained a pair on this branch, together with their older members as context.

**Time:** the structural pass is fast. The first semantic run embeds every function on the CPU, which can take many minutes on a large repository; later runs reuse a vector cache and only embed what changed. If your environment limits command duration, scan large repositories folder by folder, or let the user run the first scan.

See `references/jscpd.md` for flags, languages covered by each pass, and thresholds.

## 4. Triage the candidates

Candidates aren't findings. Read only the listed line ranges (`sed -n 'START,ENDp' FILE`), starting from the top of the ranking. Triage at most about 15 clusters per run, and report the rest as a count.

Put each cluster into one of three groups:

- **Same purpose.** The members solve the same problem and could share one implementation. This is a finding.
- **Intentional variation.** They're similar, but the differences are deliberate: different domain rules, performance constraints, or API contracts. Mention it only if the variation looks accidental.
- **False positive.** Same shape, different job, such as boilerplate, DTOs, route tables, or test setup. Drop it.

If a cluster member looks generated but wasn't excluded (a generator that writes no header and uses an ordinary file name), drop it from the cluster without triaging it. List it in the report as missed by detection, and suggest marking it `linguist-generated` in `.gitattributes`. Don't edit that file yourself.

For each "same purpose" cluster, find the likely canonical member: the one with the most call sites (`rg -w <function_name>`), tests, or the clearest name and location. Don't decide for the user when it's unclear.

Be stricter with semantic pairs than structural ones, since the embedding pass is experimental and produces more look-alikes.

## 5. Report

Lead with what matters for the current task. In `working-tree` and `branch` mode, that's whether the new code duplicates something that already existed:

```
packages/users/src/credit.py:1-12 show_balance() reimplements money formatting that
already exists in packages/billing/src/money.py:1-12 format_amount() (also copied in
packages/orders/src/display.py:1-13). format_amount has 14 call sites and tests;
consider calling it instead.
```

Then:
- the other confirmed clusters, one short entry each, with `file:line` for every member;
- a count of the clusters dropped as intentional or false positives;
- what wasn't covered: semantic pass skipped, languages outside a pass, paths ignored, clusters beyond the triage limit, and the number of generated files excluded (with any you dropped by hand);
- the command as run.

Don't refactor, delete, or edit anything. Offer to consolidate a specific cluster and wait for the user's answer.

If the scan finds nothing, say so in one line, along with which passes ran.

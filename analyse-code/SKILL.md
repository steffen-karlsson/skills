---
name: analyse-code
description: Run the project's own code analysis — linters, formatters in check mode, dependency audits. Discovers the right commands from build files (Makefile, justfile), pre-commit and hook configs, CI workflows, and tool configs (.golangci.yml, clippy.toml, eslint.config.*). Reports findings without fixing them, and says so when nothing relevant is defined. Use when asked to analyse, analyze, lint, or audit code — not for code review or judgment calls.
---

# Analyse Code

Run the project's *own* analysis tooling and report what it finds. The skill's job is discovery and honest reporting — never impose tools the project hasn't adopted, and never fix anything unless asked.

## Ground rules

- **Match the repo before your own taste.** The project's build files, configs, and CI define what "analyse" means here. A config file only adopts the tool it configures — a bare `Cargo.toml`, `package.json`, or `pyproject.toml` with no tool/lint section does not count as adopting a linter.
- **Analysis is read-only.** Anything that would modify files (formatters, `--fix` modes, many pre-commit hooks) runs in check mode or is skipped and offered as a question. Verify, don't trust: run `git status --porcelain` before and after each tool. If tracked files changed, report it. Writes to caches and build dirs (`target/`, `.ruff_cache`, `.mypy_cache`, `node_modules/`) are fine and expected — don't flag them.
- **Don't invent facts.** Report only what the tools printed, with exit codes. Exit 1 usually means findings; exit 2 and up usually means a broken config or crash (ruff, eslint, mypy all follow this). A tool failure is neither a pass nor a list of findings — report it as its own thing.
- **Interpret, don't dump.** Summarize and group findings with `file:line` references; with large output (more than about ten findings) give counts per category and the top few examples, and offer the full list.
- **Scale length to substance.** Two findings get two findings; a clean run gets one line. No filler vocabulary (robust, seamless, leverage, comprehensive, "it's worth noting") — plain statements of what ran and what it found.
- **Discovery reads; it doesn't run.** Project commands execute arbitrary code, so inspect before running: `make -n <target>`, `just --dry-run`, or read the script body. Note that `npm run lint` also runs any `prelint` and `postlint` scripts.
- **One ask, not five.** Run everything that is safe and read-only, collect the open questions — missing tools, writing formatters, network-dependent scans, test-including targets — and ask them together at the end.
- **Network tools wait.** Compilation fetching the project's own dependencies (first `cargo clippy` build, `golangci-lint` cache warmup) is normal — note it and move on. Tools whose purpose is external data — `cargo audit`, `npm audit`, `pip-audit`, advisory-database queries — do not run by default; they go in the end-of-run ask.

## Workflow

1. **Scope.** Default to the whole repo. Only ask if the user's wording points at a diff or a specific path; if a tool can't take a path, run repo-wide and filter the report.

2. **Monorepo check.** If packages define their own configs or nested Makefiles, discover analysis per package and report per package when they differ.

3. **Discover from all sources.** Read all of these — don't stop at the first hit; precedence comes in the next step.

   **a. Task runners and build files** — read the files; don't execute them during discovery:
   - `Makefile`: targets like `lint`, `check`, `analyze`/`analyse`, `audit`, `fmt`, `verify` (`grep -E '^[a-zA-Z0-9_-]+:' Makefile`)
   - `justfile`/`Justfile`, `Taskfile.yml`, `package.json` (`scripts`), `tox.ini`, `noxfile.py`, `pyproject.toml` (`[tool.poe.tasks]`, `[tool.pdm.scripts]`, `[tool.hatch.envs.*].scripts`), `scripts/` directory
   - `build.gradle(.kts)` and `pom.xml`: parse for analysis plugins (spotbugs, checkstyle, spotless, detekt) — don't run Gradle or Maven during discovery

   **b. Hook configs** — one of the most common places projects define analysis:
   - `.pre-commit-config.yaml`, lefthook (`lefthook.yml`), husky + lint-staged (`.husky/`, `lint-staged` in `package.json`)
   - Many pre-commit hooks are fixers (`--fix`, `trailing-whitespace-fixer`, `end-of-file-fixer`) — apply the read-only rule to them

   **c. CI workflows** — what runs on PRs is what the project considers analysis:
   - `.github/workflows/*.yml`, `.gitlab-ci.yml`, `.circleci/config.yml`, `Jenkinsfile`
   - Extract the lint/check/analyse/audit steps and their exact commands, including pinned versions and arguments

   **d. Tool configs** — a config adopts only the tool it configures:

   | Language | Config | Command |
   |---|---|---|
   | Rust | `clippy.toml` / `.clippy.toml` | `cargo clippy` |
   | | `rustfmt.toml` / `.rustfmt.toml` | `cargo fmt --check` |
   | | `deny.toml` | `cargo deny check` |
   | | `.cargo/audit.toml` | `cargo audit` |
   | Go | `.golangci.yml` / `.golangci.yaml` | `golangci-lint run` |
   | | `staticcheck.conf` | `staticcheck ./...` |
   | JS/TS | `eslint.config.*` / `.eslintrc*` | `eslint .` |
   | | `.prettierrc*` | `prettier --check .` |
   | | `biome.json` | biome check via the package manager's exec |
   | Python | `ruff.toml`, or `[tool.ruff]` in pyproject | `ruff check .` |
   | | `.flake8`, or the flake8 section of `setup.cfg` | `flake8` |
   | | `mypy.ini`, or `[tool.mypy]` in pyproject | `mypy .` |
   | Java/Kotlin | `detekt.yml` | `detekt` |
   | | checkstyle/spotbugs config referenced from the build file | the build's target for it |
   | C/C++ | `.clang-format` | `clang-format --dry-run --Werror` |
   | | `.clang-tidy` **plus** `compile_commands.json` or `compile_flags.txt` — clang-tidy needs one of them | `clang-tidy` |
   | Ruby | `.rubocop.yml` | `rubocop` |
   | Shell | `.shellcheckrc` | `shellcheck` |

   Illustrative, not exhaustive — any linter/formatter/audit config you recognize counts.

4. **Precedence.** Project targets (a) beat raw commands (c, d) — they wrap the tool with the right arguments. Hooks (b) and CI (c) are evidence of adoption and of the right arguments. If sources disagree (CI runs different flags than the Makefile), run the more specific one and mention the discrepancy in the report.

5. **Inspect before running.** For each candidate, check what it actually does: `make -n <target>`, `just --dry-run`, or read the body. A target that includes the test suite is not pure analysis — Gradle's `check` depends on `test`, and many `make check` targets bundle tests too. Say so in the report if you run it, or put it in the ask.

6. **Run.**
   - Check availability in the project environment, not just with `command -v`: Python and JS tools often live in `.venv/bin` or `node_modules/.bin`, or run through `uv run`, `poetry run`, `pnpm exec`. Only report a tool as missing after checking those. Never use bare `npx` — it silently installs missing packages; use `npx --no` or the package manager's exec.
   - One tool at a time. Capture output and exit code for each.
   - `git status --porcelain` before and after each run.
   - Missing tool → don't install; it goes in the ask.

7. **Report.** Aim for this shape:

   ```
   Analysis: 3 tools discovered (Makefile, .golangci.yml, CI workflow)

   - golangci-lint run — exit 1, 14 findings
     correctness: token.go:42 unhandled error from Verify; token.go:87
     shadowed err; http/client.go:31 nil-deref candidate
     style (11): 9x unused-parameter in http/, 2x ineffectual-assign
     Full list available on request.
   - cargo fmt --check — exit 1, 3 files unformatted (src/main.rs, …)
   - make audit — not run: shells out to cargo audit, which queries the
     advisory DB over the network. Run it?

   No tracked files changed. Caches written: .golangci cache.
   ```

   - For each tool: the command as executed, exit status, findings with `file:line`
   - Use the tool's own categories where it has them (clippy's lint groups, golangci-linters); use "other" when mapping is guesswork. Show counts per category only when there are more than about ten findings — otherwise just list them
   - Anything discovered but not run, with the reason, as one collected ask
   - Do not fix anything. Offer next steps — applying fixes, or judgment calls to a review skill if one is available — and wait for the answer

## If nothing relevant is found

If the project defines no analysis commands anywhere — no build-file targets, no hooks, no CI steps, no tool configs — **do nothing and say exactly that**: tell the user you cannot find anything relevant to analyse the code, and list briefly where you looked. Do not fall back to running language-default tools the project never adopted, and do not set up new tooling unless the user asks for it.

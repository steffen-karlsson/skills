# jscpd reference for finding similar code

This reference is written against jscpd 5.4.3. Run `jscpd --help` to check the flags in the installed version.

## Passes and what they catch

| Pass | Flag | Catches | Languages |
|---|---|---|---|
| Exact | (default) | Copy-paste (Type-1) | 220+ formats |
| Renamed | `--ignore-identifiers`, `--ignore-literals` | Copies with renamed names or changed values (Type-2) | 220+ formats |
| Gap | `--max-gap-lines N` | Copies with a few edited lines (Type-3) | 220+ formats |
| Structural | `--similarity[=R]` | Functions whose normalized syntax trees share at least R of their subtrees (Type-3) | JavaScript, TypeScript, Python, Java, Kotlin, Scala, C#, Go, Rust, C, C++, PHP, Ruby, Swift, Clojure |
| Semantic | `--semantic` | Functions that do the same job written differently, within or across languages (Type-4, experimental) | JavaScript, TypeScript, JSX, TSX, Vue, Svelte, Astro, Python, Rust, Go, Java, Kotlin, C#, C, C++, PHP, Ruby, Scala, Swift |

Reimplementations are mostly caught by the semantic pass and partly by the structural pass. The exact, renamed, and gap passes only find copies.

Limits worth stating in a report:
- Both the structural and semantic passes compare whole functions. A duplicated block inside a larger function only shows up in the exact or gap passes.
- Small functions are skipped. For `--similarity`, that's anything under `--min-nodes` (20 by default). For `--semantic`, it's anything under `--min-lines` or `--min-tokens`.
- `--similarity` leaves test files out.
- A language outside a pass's list isn't checked by that pass at all.

## Thresholds

- `--similarity` defaults to 0.8. At 0.7 it finds more reimplementations, along with more look-alikes to triage.
- Each embedding model has calibrated thresholds for `--semantic`. Run `jscpd --semantic-models` to see them. The default model, CodeRankEmbed, uses 0.6375 within one language and 0.4125 across languages. Override them with `--semantic-same-threshold` and `--semantic-threshold`. A pair must also be each function's closest match, which keeps the noise down.

## Embedding models

- `jscpd --semantic-download` fetches CodeRankEmbed (MIT, 548 MB) into `~/.cache/jscpd/models`. After that, scans run locally on the CPU and make no network calls.
- `jscpd --semantic-download jina-embeddings-v2-base-code` fetches a smaller alternative (Apache-2.0, 324 MB).
- `--semantic-url URL` uses an OpenAI-compatible embeddings API instead, such as Ollama at `http://localhost:11434/v1`. An API key is read from `JSCPD_SEMANTIC_API_KEY`. A remote URL sends the codebase's functions to that service.
- If the model is missing, jscpd fails with a clear error rather than downloading it.
- Vectors are cached per set of scanned paths, so repeat runs only embed functions whose code changed. `--semantic-rebuild-cache` forces a full re-embed.

## Scan commands

SKILL.md has the full sequence. Keep these rules in mind when adapting it:
- Always pass `-o` with a directory outside the repository, because file reporters write into the working tree otherwise.
- `--changed` writes `.jscpd-baseline.json` at the repository root unless `--baseline` points elsewhere.
- `--baseline-from-ref REF` builds the baseline from the ref and writes no file. Clones absent from it are marked `"isNew": true` in the JSON.
- `--ignore` replaces the config file's `ignore` list instead of adding to it, so pass extra globs to `generated.py --ignore`.
- A config file's `path` is resolved relative to the config file, so pass scan paths on the command line.
- `-r ai` prints a compact one-line-per-pair list. It's handy for a quick look, but it doesn't mark new clones.

## JSON report fields

The report is `jscpd-report.json`, holding `duplicates[]` and `statistics`. Each duplicate has:
- `firstFile` and `secondFile`, each with `name`, `start`, and `end` (lines)
- `kind`: `exact`, `renamed`, `similar`, or `semantic`
- `method`: `ast` or `gap` for `similar` clones
- `similarity`
- `isNew`: compared with a baseline or base ref
- `lines`, `tokens`, and `fragment`

`cluster.py` reads this file.

## Noise control

- Generated files are excluded by `generated.py`. Vendored, fixture, and migration code goes in its `--ignore`. jscpd already respects `.gitignore`.
- `--skip-local` drops clones where both fragments are in the same directory. This is useful for an audit focused on cross-module reimplementations.
- `--skip-isolated "packages/a|packages/b"` drops clones between folders that are meant to stay independent.
- `jscpd:ignore-start` and `jscpd:ignore-end` comments exclude a region of code.

## Preventing duplicates before writing

`jscpd --mcp .` serves an MCP server whose `check_duplication` tool checks a snippet against the codebase. If it's configured in the agent's environment, check a draft implementation against it before writing the code into the repository. The CLI equivalent is to write the code and then run the `working-tree` mode.

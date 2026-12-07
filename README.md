# Coding agents in ordinary software projects

A daily observation of a **fixed, curated panel of 30 public open-source projects**: do they carry instruction or configuration files for coding agents (`AGENTS.md`, `CLAUDE.md`, Copilot instructions, Cursor rules and similar)? Six projects each from geospatial software, scientific software, web, developer tools and systems software. The collector runs every day at **06:37 Europe/Berlin** until 17 September 2027.

## Results so far

Snapshot of 6 December 2026, after 80 complete daily observations since 17 September 2026 (one day, 1 December, has no observation). Current numbers are always in the [`data` branch](https://github.com/Dolcruz/coding-agent-adoption-tracker/tree/data).

| | 17 Sep 2026 | 6 Dec 2026 |
| --- | --- | --- |
| Projects with at least one agent file | 12 of 30 (40.0%) | 13 of 30 (43.3%) |
| Agent files found in total | 28 | 33 |

| Field | Projects with agent files (6 Dec 2026) |
| --- | --- |
| Developer tools | 3 of 6 |
| Scientific software | 3 of 6 |
| Systems software | 3 of 6 |
| Geospatial software | 2 of 6 |
| Web | 2 of 6 |

- Of the 33 files, 28 are `AGENTS.md`, 4 belong to Claude Code (`CLAUDE.md` or `.claude/`) and 1 is a Copilot instruction file.
- The only project that changed status in the window is QGIS: an `AGENTS.md` appeared on 22 September, was gone on 24 September and has been present again since 8 October.
- Projects with agent files on 6 December: QGIS, GDAL, pandas, SymPy, xarray, Django, Svelte, Git, Neovim, ESLint, Caddy, Prometheus, Grafana.

Thirty hand-picked projects are a small panel. These numbers describe this panel and nothing beyond it.

## What is measured

The collector looks for `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Copilot instructions, Cursor rules and a few other agent configuration files. Nested instruction files in real parts of a project count as well. Test fixtures, examples, templates, vendored content and build directories are excluded. Symlinks are flagged; their targets are not downloaded.

For every project the collector stores a stable repository identifier, the immutable tree SHA, the file path and the blob SHA. This shows when files are added, removed or changed **between observations**. Short-lived changes between two runs can go unseen. The first time a file shows up in the tracker is not the date it was originally introduced. Third-party code is never executed, agent instructions are never followed, and file contents are not downloaded.

## What the numbers do not say

Agent files indicate that a project has prepared for coding agents. They are **no evidence of how often agents are used, of productivity, or of how many developers use them**. The panel is not a random sample of GitHub. Projects were chosen by field, not by whether they had agent files, and the selection is documented in `config.json`. Missing or truncated repository trees stay unknown and are not counted as "no files". The overall share is only computed when the whole panel was observed.

Output files: `repositories_latest.csv`, `marker_evidence.csv`, `repository_history.csv`, `categories_latest.csv`. The Actions token that GitHub provides automatically is enough for public reads; no personal key is needed.

## How it runs

Everything runs on GitHub Actions. Code lives on `main`, the automatically committed observations on `data`. [Reports](https://github.com/Dolcruz/coding-agent-adoption-tracker/tree/data/reports) · [Runs](https://github.com/Dolcruz/coding-agent-adoption-tracker/actions/workflows/collect.yml).

The README on `data` shows the latest evaluation. Shared reports are `SUMMARY.md`, `latest.json`, `daily.csv`, `source_coverage.csv` and an HTML dashboard. Seven-day comparisons are only computed when complete, matching observations exist. GitHub schedules can be delayed; the actual observation time is stored.

`observations/YYYY-MM-DD/*.json.gz` is immutable. A complete daily value is never replaced by a later failed run. Configuration and measurement code together form the `protocol_id`; any change to them starts a separate series. Raw evidence consists of metadata and immutable tree and file IDs, not of downloaded third-party code.

Failures are stored together with partial results and stay visible. There are no false zeros, and a green software test does not prove complete coverage.

### Why the generated reports are in German

The report text on the `data` branch is written by `tracker.py` and `common.py`. Both files are hashed into the `protocol_id`, so translating the strings in them would end the current series and start a new one. The code and its German report strings are therefore left as they are for now. This README and the column names in all CSV files are in English.

## Operation and development

Run it immediately: **Actions → Daily observation → Run workflow**. Stop it by disabling that workflow; existing data stays. Configuration: `config.json`. Security and operating limits: `SECURITY.md`.

Python 3.11+ standard library only. `python -m unittest discover -v` also exercises a real Git store and restore cycle. GitHub Actions uses the allowance of the account; no services are purchased.

## License

Code: MIT, see [LICENSE](LICENSE). The observations on the `data` branch are metadata about public repositories (paths and SHAs) and may be reused with attribution.

## Primary sources

- https://agents.md/
- https://docs.github.com/en/rest/git/trees
- https://docs.github.com/en/rest/repos/repos#get-a-repository
- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax

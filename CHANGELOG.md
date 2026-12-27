# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- [Documents and diagrams](docs/documents.md): the skill `document-design` with a colour theme and a check of the finished page, and the data of
  45 runs. It is a suggestion; no other part of the kit uses it.
- [Similar projects](docs/similar-projects.md): 100 repositories with the same goal, their ideas and their numbers.
- Guides on long tasks, requests, context, effort, Plan mode, knowledge, checks, instruction files, several agents, safety and
  headless runs.
- The data of four studies with 2,277 runs of Claude Code, and the pages and charts made from it.
- [Blueprint](blueprint/README.md): a complete setup, for your home folder and for a project.
- The kit: `long-task.sh`, `kb.py`, `guard.py`, `stop-gate.sh`, and settings to merge.

### Fixed
- The README recommended summary rules together with a review for one long session. That combination was one of the worst (84.9%, 2 of 8 runs
  gave up).
- The 95% ranges were too narrow. They are now over the tasks: small steps against one session +8 points, 1 to 15 instead of 4 to 13.
- Several sentences said more than the runs show: what a compaction can touch, where the price advantage comes from, what a fresh session
  with the request did.

### Changed against the tested files
- `long-task.sh` has a readable layout, prints refused commands, and stops when two sessions in a row did not finish a step. Its
  prompts are unchanged.
- `stop-gate.sh` works on macOS, which has no `timeout` command. Before, it held Claude there whatever the check said.

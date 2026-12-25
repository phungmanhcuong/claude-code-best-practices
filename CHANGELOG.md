# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Guides on long tasks, requests, context, effort, Plan mode, knowledge, checks, instruction files, several agents, safety and
  headless runs.
- The data of four studies with 2,277 runs of Claude Code, and the pages and charts made from it.
- [Blueprint](blueprint/README.md): a complete setup, for your home folder and for a project.
- The kit: `long-task.sh`, `kb.py`, `guard.py`, `stop-gate.sh`, and settings to merge.

### Changed against the tested files
- `long-task.sh` has a readable layout, prints refused commands, and stops when two sessions in a row did not finish a step. Its
  prompts are unchanged.
- `stop-gate.sh` works on macOS, which has no `timeout` command. Before, it held Claude there whatever the check said.

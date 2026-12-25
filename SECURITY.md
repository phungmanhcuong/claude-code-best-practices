# Security

## What the kit does on your machine

`long-task.sh` lets Claude change files in your repository without asking (`acceptEdits`), and run the commands that you name. Use it in
a repository where a wrong change costs nothing: everything committed, no real secrets, and a container for work nobody watches.
`guard.py` is a text filter with [known gaps](docs/safety.md#the-guard), not a sandbox.

`kb.py setup` installs three Python packages and loads a model file, whose checksum it compares. `kb past` reads the transcripts of your
own Claude Code sessions. Both stay on your machine, but what a search prints is read by Claude.

## Reporting a vulnerability

Please do not put exploit details in a public issue. Open an issue titled "Security contact" with no details, and the maintainer will
reply with a private channel. Then send the version or commit, what you observed, and how to reproduce it.

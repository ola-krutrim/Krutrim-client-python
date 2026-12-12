# Krutrim Sandbox templates

Container images for the Sandbox BYOC path (`create_sandbox(image_uri=...)`).

Published by `.github/workflows/publish-templates.yml` on a `template-v*` tag, to
`ghcr.io/ola-krutrim/sandbox-<template>`.

## Templates

21 templates, all published as `ghcr.io/ola-krutrim/sandbox-<name>`.

| template | contents |
|---|---|
| `aider` | Aider pair-programming agent |
| `browser-playwright` | Playwright with Chromium, Firefox and WebKit |
| `bun` | Bun runtime and package manager |
| `claude-code` | Anthropic Claude Code CLI |
| `code-interpreter` | Python data stack and Jupyter kernel |
| `codex` | OpenAI Codex CLI |
| `computer-use` | Xvfb and a real Chromium for browser-driving agents |
| `data-science` | scikit-learn, scipy, polars, duckdb |
| `database` | PostgreSQL, SQLite and Redis |
| `deno` | Deno runtime |
| `documents` | Pandoc and LaTeX for PDF and document conversion |
| `ffmpeg` | ffmpeg and image tooling |
| `golang` | Go toolchain |
| `hermes` | Hermes Agent, the Nous Research open-source agent |
| `java` | Temurin JDK 21, Maven, Gradle |
| `nodejs` | Node 22 LTS with pnpm and yarn |
| `opencode` | OpenCode agent CLI |
| `php` | PHP CLI with Composer |
| `ruby` | Ruby with bundler |
| `rust` | Rust toolchain via rustup |
| `terminal-bench` | tmux, asciinema and terminal tooling |

## Legacy runtime images

These image recipes target the removed legacy Sandbox BYOC agent contract.
They remain here as image assets; their publishing workflow is unchanged.
They are not guaranteed to work as service templates and must not be used as
an automatic replacement for the removed `image_uri` SDK workflow.

For `/sandbox/v1`, use the service's documented template/image contract and
available catalog instead. See the [service guide](../docs/sandbox-service.md)
and [migration guide](../docs/sandbox-migration.md). No image publishing or
service deployment is part of this SDK removal.

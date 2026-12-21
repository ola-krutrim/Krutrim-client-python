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
| `computer-use` | On-demand Xvfb desktop with Fluxbox, Chromium, VNC/noVNC, and GUI automation tools |
| `data-science` | scikit-learn, scipy, polars, duckdb, and Jupyter |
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
| `terminal-bench` | Terminal-Bench (`tb`), uv, pytest, Docker CLI with Compose/Buildx, tmux, and asciinema |

The `terminal-bench` image includes Docker client tools. Running `tb` workloads
that launch containers requires access to a compatible Docker daemon.

The `computer-use` desktop starts on demand. Run `with-display fluxbox` in a
background command when you need a window manager. Use `with-display` for GUI
commands in other sandbox sessions so they reuse the same display:

```sh
with-display xdotool getdisplaygeometry
with-display scrot /app/screenshot.png
```

For interactive viewing, use separate sandbox sessions to run the following
commands. VNC and noVNC listen on loopback. Use an authorized tunnel to reach
noVNC at port 6080 and open `/vnc.html`.

```sh
# First session. Set a VNC password when prompted.
umask 077
mkdir -p "$HOME/.vnc"
x11vnc -storepasswd "$HOME/.vnc/passwd"
with-display x11vnc -localhost -rfbauth "$HOME/.vnc/passwd" -forever

# Second session.
websockify --web=/usr/share/novnc 127.0.0.1:6080 127.0.0.1:5900
```

## Legacy runtime images

These image recipes target the removed legacy Sandbox BYOC agent contract.
They remain here as image assets; their publishing workflow is unchanged.
They are not guaranteed to work as service templates and must not be used as
an automatic replacement for the removed `image_uri` SDK workflow.

For `/sandbox/v1`, use the service's documented template/image contract and
available catalog instead. See the [service guide](../docs/sandbox-service.md)
and [migration guide](../docs/sandbox-migration.md). No image publishing or
service deployment is part of this SDK removal.

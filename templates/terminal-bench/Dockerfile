# Krutrim Sandbox template — terminal bench
#
# Terminal tooling for agent benchmarking and recorded sessions.
# Builds on sandbox-base, which carries the BYOC contract (agent, 8871, /app, UID 1000).

ARG BASE_TAG=latest
FROM docker:29.10.2-cli AS docker-client
FROM ghcr.io/ola-krutrim/sandbox-base:${BASE_TAG}

USER root

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       tmux asciinema expect jq ripgrep fd-find bat tree htop \
    && rm -rf /var/lib/apt/lists/*

# Terminal-Bench calls Docker Compose to build and run task containers.
COPY --from=docker-client /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker-client /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/
RUN /opt/venv/bin/pip install --no-cache-dir terminal-bench==0.2.18 uv==0.14.0 pytest==9.2.0

RUN chown -R 1000:1000 /app
USER 1000

#!/usr/bin/env bash
# Record the machine, tool and package versions used for the results.
# Writes docs/environment.txt and requirements-lock.txt (run inside the venv).
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
{
  echo "date (UTC): $(date -u '+%Y-%m-%d %H:%M')"
  echo "os: $(lsb_release -ds 2>/dev/null) | kernel: $(uname -r)"
  echo "cpu cores: $(nproc) | ram: $(free -g | awk '/Mem:/{print $2}') GB"
  echo "codeql: $(codeql --version | head -1)"
  echo "gcc: $(gcc --version | head -1)"
  echo "ctags: $(ctags --version | head -1)"
  echo "python: $(python --version 2>&1)"
  echo "git commit: $(git -C "$ROOT" rev-parse --short HEAD)"
} > "$ROOT/docs/environment.txt"
pip freeze --exclude-editable > "$ROOT/requirements-lock.txt"
cat "$ROOT/docs/environment.txt"
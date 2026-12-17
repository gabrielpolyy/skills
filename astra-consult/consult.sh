#!/usr/bin/env bash
# Pin the consultant; only an explicit --effort argument overrides its default.
set -euo pipefail
# CDPATH is cleared: with it set, `cd` prints the directory and corrupts the capture.
skill_dir="$(CDPATH= cd -- "$(dirname "$0")" && pwd -P)"
export REVIEW_BACKEND=codex
export REVIEW_MODEL=gpt-6.3-astra
export REVIEW_EFFORT=xhigh
exec bash "$skill_dir/../scripts/review.sh" --consult "$@"

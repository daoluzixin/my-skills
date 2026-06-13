#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(cd "$SCRIPT_DIR/../../computer-use/scripts" && pwd)"

exec "$BASE_DIR/build_macos_binaries.sh" "$@"

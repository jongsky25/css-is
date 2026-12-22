#!/usr/bin/env bash
# Install only in a freshly hash-locked Linux 3.11 environment.
set -euo pipefail
cd "$(dirname "$0")/.."
python_bin="${1:?pass the test environment Python executable}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
if [[ "${2:-}" == --native ]]; then
  # Cloud workspaces with the same compiler can reproduce the pinned hash.
  "$python_bin" security/build_pillow.py "$work/out"
else
  docker build --target pillow-output --output "type=local,dest=$work/out" .
fi
"$python_bin" security/pillow_backport.py --install "$work/out/imagemath.so"
if [[ -n "${PILLOW_JUNIT:-}" ]]; then
  "$python_bin" -m pytest -q "$work/out/test_imagemath_lambda_eval.py" --junitxml="$PILLOW_JUNIT"
  "$python_bin" -c 'from scripts.check_release import check_junit
import sys
if check_junit(sys.argv[1]) != 26:
    sys.exit("Expected 26 upstream Pillow tests")' "$PILLOW_JUNIT"
fi

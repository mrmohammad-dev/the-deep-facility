#!/usr/bin/env bash
# Runs the automated tests headless. Fails on any script error, even one a suite missed.
#   bash tools/ci/run_tests.sh [log file]
set -euo pipefail
cd "$(dirname "$0")/../.."

log="${1:-test.log}"
status=0
timeout 900 godot --headless --path . res://tests/test_runner.tscn 2>&1 | tee "$log" || status=$?

if grep -nE "SCRIPT ERROR|Parse Error|Failed to load script" "$log"; then
  echo "::error::Godot reported script errors (listed above)."
  exit 1
fi
if [[ $status -ne 0 ]]; then
  echo "::error::The test runner exited with status $status (124 means it timed out)."
  exit "$status"
fi
if ! grep -q "ALL TESTS PASSED" "$log"; then
  echo "::error::The tests did not finish."
  exit 1
fi

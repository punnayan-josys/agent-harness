#!/usr/bin/env bash
set -euo pipefail

required_files=(
  "AGENTS.md"
  "docs/product-spec.md"
  "docs/architecture.md"
  "docs/eval-rubric.md"
  "features.json"
  "progress.jsonl"
  "scripts/init.sh"
  "scripts/verify.sh"
  ".harness/manifest.json"
)

for path in "${required_files[@]}"; do
  test -f "$path"
done

python3 -m json.tool features.json >/dev/null
python3 -m json.tool .harness/manifest.json >/dev/null

echo "Harness verification passed."

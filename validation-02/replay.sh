#!/bin/bash
# Run from validation-02 with seeded projects, on Linux AMD64.
set -euo pipefail

test "$(poly --version)" = "poly 0.2.0"
work=$(mktemp -d)
echo "Run directory: $work"
mkdir "$work/final"
for project in ecommerce document-management business-intelligence; do
    cp -a "$project" "$work/"
done
cp -a original.sh reports tests "$work/"
cd "$work"
node_modules=$(mktemp -d)
npm install --prefix "$node_modules" playwright-core@1.66.0 @sparticuz/chromium@158.0.1
cp reports/browser.mjs "$node_modules/"
export BROWSER_TOOLS="$node_modules"
failed=0
bash original.sh final || failed=1
bash tests/run.sh contract functional archive uncertain recovery processor limits fairness saturation lifecycle browser containers timeout memory long || failed=1
BASE_PORT=9581 AUDIT=1 python3 tests/soak.py || failed=1
grep -H 'exit ' final/*.log | tail -50
exit "$failed"

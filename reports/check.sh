#!/bin/bash
set -eu
for project in ecommerce document-management business-intelligence; do
  (
    cd "$project"
    export PATH="$PWD/.venv/bin:$PATH"
    poly validate
    poly doctor
    node --check public/js/site.js
    case "$project" in
      ecommerce) php tests/php/orders.php ;;
      document-management) python3 tests/python/files.py ;;
      business-intelligence) python3 tests/python/check.py ;;
    esac
    python3 tests/python/web.py
  )
done
python3 reports/inputs.py

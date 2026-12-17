#!/bin/bash
set -u
test "$(poly --version)" = "poly 0.2.0" || exit 1
export LARGE=1
failed=0
for test in "$@"; do
    (time python3 -u "tests/$test.py") >"final/$test.log" 2>&1
    code=$?
    echo "$test exit $code" | tee -a "final/$test.log"
    if [ "$code" != 0 ]; then failed=1; fi
done
exit "$failed"

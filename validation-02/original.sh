#!/bin/bash
set -u
dest=$1
mkdir -p "$dest"
failed=0
run_test() {
    echo "$*"
    time "$@"
    code=$?
    echo "exit $code"
    return "$code"
}
{
    date -u
    poly --version
    sha256sum "$(command -v poly)" */.poly/poly-linux
    uname -a
    lscpu | head -17
    cat /sys/fs/cgroup/{cpu.max,memory.max}
    python3 --version
    php -v
    node -v
} >"$dest/env.log"
run_test python3 reports/servers.py bash reports/check.sh >"$dest/check.log" 2>&1 || failed=1
run_test python3 reports/servers.py node "${BROWSER_TOOLS:-/tmp/pfb}/browser.mjs" >"$dest/legacy-browser.log" 2>&1 || failed=1
run_test python3 -u reports/probe.py >"$dest/probe.log" 2>&1 &
probe=$!
run_test python3 reports/contention.py >"$dest/contention.log" 2>&1 || failed=1
run_test python3 -u reports/bench.py >"$dest/bench.log" 2>&1 && cp reports/raw.json "$dest/" || failed=1
wait "$probe" || failed=1
exit "$failed"

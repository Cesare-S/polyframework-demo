#!/bin/bash
set -u
export LOCAL_UID=$(id -u) LOCAL_GID=$(id -g)
port=8080
failed=0
for project in ecommerce document-management business-intelligence; do
  port=$((port+1))
  (
    cd "$project" || exit 1
    docker compose config -q || exit 1
    trap 'docker compose logs; docker compose down' EXIT
    timeout 240 docker compose up --build -d || exit 1
    sleep 2
    docker compose ps
    curl -fsS --retry 8 --retry-all-errors --retry-delay 1 --max-time 5 "http://127.0.0.1:$port/" -o /dev/null && echo "PASS $project"
    python3 tests/python/web.py || exit 1
  ) >"reports/$project-docker.log" 2>&1 || failed=1
  tail -10 "reports/$project-docker.log"
done
exit "$failed"

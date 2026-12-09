#!/usr/bin/env bash
set -euo pipefail
img="${1:-agent-operation-lab:ci}"
name="event-ledger-smoke-${BASHPID}"
vol="${name}-data"
scratch="$(mktemp -d)"
cleanup(){ docker rm -f "$name" >/dev/null 2>&1 || true; docker volume rm "$vol" >/dev/null 2>&1 || true; rm -r "$scratch"; }
trap cleanup EXIT
docker volume create "$vol" >/dev/null
docker run -d --name "$name" -v "$vol:/data" -p 127.0.0.1::8000 "$img" >/dev/null
ready(){
  local port
  port="$(docker port "$name" 8000/tcp | sed -n 's/^127\.0\.0\.1://p' | head -n1)"
  test -n "$port"
  base="http://127.0.0.1:$port"
  curl --noproxy '*' --silent --show-error --max-time 2 --retry 10 --retry-all-errors --retry-delay 1 --fail "$base/" >/dev/null
}
ready
fixture='{"id":"demo-docker","type":"publication.completed","payload":{"reference":"SYNTH-DOCKER"}}'
post(){
  curl --noproxy '*' -sS -o "$scratch/$1" -w '%{http_code}' -H 'Content-Type: application/json' -d "$fixture" "$base/events"
}
test "$(post initial.json)" = 201
docker rm -f "$name" >/dev/null
docker run -d --name "$name" -v "$vol:/data" -p 127.0.0.1::8000 "$img" >/dev/null
ready
curl --noproxy '*' -fsS "$base/events/demo-docker" > "$scratch/loaded.json"
cmp "$scratch/initial.json" "$scratch/loaded.json"
test "$(post replay.json)" = 200
cmp "$scratch/initial.json" "$scratch/replay.json"
printf 'Docker loopback: 201, persisted after container replacement, then 200 for replay.\n'

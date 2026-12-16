#!/bin/sh
set -eu
case "${1:-demo}" in demo|live) mode="${1:-demo}";; -h|--help) echo 'Usage: scripts/start.sh [demo|live] (WEB_PORT override supported)'; exit 0;; *) echo 'Mode must be demo or live' >&2; exit 2;; esac
cd "$(dirname "$0")/.."
docker info >/dev/null
docker compose version >/dev/null
if [ ! -f .env ]; then
  command -v openssl >/dev/null || { echo 'openssl required to generate local credentials' >&2; exit 1; }
  umask 077
  cp .env.example .env
  for role in ADMIN MIGRATOR WORKER API; do
    password=$(openssl rand -hex 24)
    sed "s/GENERATE_LOCAL_${role}_PASSWORD/$password/" .env > .env.tmp
    mv .env.tmp .env
  done
fi
export APP_MODE="$mode"
docker compose -p "seismoscope-$mode" build api web
port="${WEB_PORT:-$(sed -n 's/^WEB_PORT=//p' .env)}"
port="${port:-8080}"
if command -v ss >/dev/null && ss -ltn | awk '{print $4}' | grep -q ":$port$"; then
  own=$(docker compose -p "seismoscope-$mode" port web 80 2>/dev/null || true)
  case "$own" in *":$port") :;; *) echo "Port $port in use; set WEB_PORT" >&2; exit 1;; esac
fi
if [ "$mode" = live ]; then
  docker compose -p "seismoscope-$mode" --profile live up -d --no-build --wait --wait-timeout 180
else
  docker compose -p "seismoscope-$mode" up -d --no-build --wait --wait-timeout 180
fi
echo "SeismoScope $mode ready: http://127.0.0.1:$port"

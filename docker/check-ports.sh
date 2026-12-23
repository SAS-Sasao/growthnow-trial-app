#!/usr/bin/env bash
# 使うポートが空いているかを WSL（Linux）と Windows の両方で確かめる。
# 使われていたら、何が使っているかを出して 1 で終わる（このフォルダから起動したコンテナが使っている分は数えない）
set -euo pipefail
cd "$(dirname "$0")/.."

# .env（無ければ既定）からポートを読む。値は実行しない（source しない）
port() {
  local v="${!1:-}"
  if [ -z "$v" ] && [ -f .env ]; then
    v=$(sed -n "s/^$1=\([0-9]*\).*/\1/p" .env | tail -1)
  fi
  echo "${v:-$2}"
}
PORTS=("$(port DB_PORT 15432)" "$(port API_PORT 18000)" "$(port WEB_INTERNAL_PORT 15173)" "$(port WEB_PORTAL_PORT 15174)")

own=""
if command -v docker >/dev/null 2>&1; then
  for id in $(docker ps -q --filter label=com.docker.compose.project.working_dir="$PWD" 2>/dev/null); do
    own="$own $(docker port "$id" | sed 's/.*://' | tr '\n' ' ')"
  done
fi

PS=""
command -v powershell.exe >/dev/null 2>&1 && PS=powershell.exe

busy=0
for p in "${PORTS[@]}"; do
  case " $own " in *" $p "*) continue ;; esac
  found=""
  if command -v ss >/dev/null 2>&1; then
    l=$(ss -ltnpH "sport = :$p" 2>/dev/null || true)
    [ -n "$l" ] && found+="  [Linux] $l"$'\n'
  fi
  if [ -n "$PS" ]; then
    w=$("$PS" -NoProfile -Command "Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue | ForEach-Object { '{0} PID={1} {2}' -f \$_.LocalAddress, \$_.OwningProcess, (Get-Process -Id \$_.OwningProcess -ErrorAction SilentlyContinue).ProcessName }; exit 0" </dev/null | tr -d '\r')
    [ -n "$w" ] && found+="  [Windows] $w"$'\n'
  fi
  if command -v docker >/dev/null 2>&1; then
    c=$(docker ps --filter "publish=$p" --format '{{.Names}} ({{.Image}})' 2>/dev/null || true)
    [ -n "$c" ] && found+="  [Docker] $c"$'\n'
  fi
  if [ -n "$found" ]; then
    echo "ポート $p は使われている:" >&2
    printf '%s' "$found" >&2
    busy=1
  fi
done

if [ "$busy" -ne 0 ]; then
  echo ".env の DB_PORT・API_PORT・WEB_INTERNAL_PORT・WEB_PORTAL_PORT を空きの番号に変える" >&2
  exit 1
fi
echo "ポートは空いている: ${PORTS[*]}"

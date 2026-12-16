#!/bin/bash
# Run in foreground so that all recorder PIDs are traced to the same session.
set -euo pipefail
R="$(cd "$(dirname "$0")/../../.." && pwd)"
D="$R/.local/locale14/android"
P="$R/pipeline/localize14/android"
cd "$R"
source "$R/.local/current/pipeline/tools/env.sh"
export PATH="$R/.venv/bin:$PATH" PIXEL_STREAM=1 PYTHONDONTWRITEBYTECODE=1
for port in "${@}"; do
    [[ -e "$D/stop" ]] && break
    [[ -e "$D/stop-record-$port" ]] && continue
    while [[ "$(sysctl -n vm.loadavg|awk '{print int($2)}')" -gt 40 ]]; do
        [[ -e "$D/stop" ]] && break 2
        sleep 6
    done
    [[ -e "$D/stop" ]] && break
    ready="$D/workers/$port.ready"
    if [[ -e "$ready" ]]; then
        if kill -0 "$(cat "$D/workers/$port.pid")" 2>/dev/null;then echo "$port active";continue;fi
        mv "$ready" "$ready.$(date +%s)"
    fi
    bash "$P/boot.sh" "$port" >> "$D/logs/boot-$port.log" 2>&1 &
    owner=$!
    while [[ ! -f "$ready" ]] && kill -0 "$owner" 2>/dev/null;do sleep 2;done
    [[ -e "$D/stop" ]] && break
    [[ ! -f "$ready" ]] && continue
    pid=$(cat "$D/workers/$port.pid")
    [[ -f "$HOME/Library/Caches/TemporaryItems/avd/running/pid_$pid.ini" ]] || { echo "No gRPC descriptor $port"; continue; }
    touch "$D/workers/$port.stream" "$D/workers/$port.mmap"
    echo "record $port $(date)"
    python -u "$P/batch.py" record "$port" --scale 3 --linger 43200 --limit 2 >> "$D/logs/record-$port.log" 2>&1 &
    sleep 15
done
wait

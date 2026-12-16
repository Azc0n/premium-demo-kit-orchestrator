#!/bin/bash
# Bash 3.2 or later. Launch a read-only AVD, record a fresh English clip, restore the emulator state.
set -euo pipefail
export W="$(cd "$(dirname "$0")" && pwd -P)"
export P="$(cd "$W/../.." && pwd -P)"
export J="$P/tmessages-beta-private/TMessagesProj/src/main/java/org/telegram"
export M="$J/messenger/promodemo"
export PATH="$P/pipeline/bin:$P/pipeline/.venv/bin:$PATH"
port=${PORT:-5582}
[[ "$port" =~ ^55[0-9][02468]$ && "$port" -ge 5554 && "$port" -le 5584 ]] || { echo "Choose an unused even emulator PORT between 5554 and 5584";exit 1; }
test "$#" -gt 0 || { echo "Usage: bash replay.sh business_links [more features]";exit 1; }
jobs=()
for f in "$@";do
 [[ "$f" =~ ^[a-z_]+$ && -d "$W/clips/$f" ]] || { echo "No feature named $f";exit 1; }
 case "$f" in
  last_seen|message_privacy_legacy) jobs+=("$f:A" "$f:B");;
  message_privacy) jobs+=("$f:S" "$f:C");;
  *) jobs+=("$f");;
 esac
done
source "$P/pipeline/tools/env.sh"
cd "$W"
if [[ "${REBUILD:-0}" == 1 || ! -s "$W/pre/local.apk" ]];then
 mkdir -p "$W/pre"
 bash build.sh
 cp -c "$W/studio.apk" "$W/pre/local.new"
 mv "$W/pre/local.new" "$W/pre/local.apk"
fi
if adb devices | grep -q "^emulator-$port[[:space:]]" || lsof -ti TCP:"$port" -s TCP:LISTEN >/dev/null;then
 echo "Port $port is already in use";exit 1
fi
batch="fresh-$(date +%Y%m%d-%H%M%S)-$port"
bash boot.sh "$port" >"$W/$batch.boot" 2>&1 &
pid=$!
function finish_capture_emulator {
 if kill -0 "$pid" >/dev/null 2>&1 && adb -s "emulator-$port" emu avd name 2>/dev/null | grep -q '^pixel-paywall';then
  adb -s "emulator-$port" emu kill
 fi
}
trap finish_capture_emulator EXIT
for n in $(seq 1 130);do
 grep -q "$port ready" "$W/$batch.boot" && break
 sleep 1
done
grep -q "$port ready" "$W/$batch.boot"
DEMO_AVD_OWNER="$pid" bash run-apk.sh local "$port" "$batch" "${SCALE:-auto}" "${jobs[@]}"
for f in "$@";do
 test -s "$W/bench/$batch/mp4/$f.mp4" || { echo "No output for $f. See bench/$batch/logs";exit 2; }
 echo "$W/bench/$batch/mp4/$f.mp4"
done

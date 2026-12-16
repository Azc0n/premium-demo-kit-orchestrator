#!/bin/bash
set -euo pipefail
R="$(cd "$(dirname "$0")/../../.." && pwd)"
D="$R/.local/locale14/android"
mkdir -p "$D"/{logs,workers}
source "$R/.local/current/pipeline/tools/env.sh"
port="${1:?port}"
[[ "$port" =~ ^55[0-9][02468]$ ]] || exit 1
export ANDROID_SERIAL="emulator-$port"
if adb devices|grep -q "^$ANDROID_SERIAL[[:space:]]" || lsof -ti TCP:"$port" -s TCP:LISTEN >/dev/null; then
 echo "$port is occupied";exit 2
fi
telemetry=()
# Optional local SDK screenshot streaming. The Android Emulator writes
# credentials only to its own per-process SDK discovery descriptor.
if [[ "${PIXEL_STREAM:-1}" == 1 ]]; then
    telemetry=(-grpc "$((port+3000))" -grpc-use-token)
fi
emulator -avd pixel-paywall -read-only -no-window -no-boot-anim -no-snapshot -no-audio -gpu host ${telemetry[@]+"${telemetry[@]}"} -port "$port" > "$D/logs/emulator-$port.log" 2>&1 &
pid=$!
echo "$pid" > "$D/workers/$port.pid"
for n in $(seq 1 120);do
 [[ "$(adb shell getprop sys.boot_completed 2>/dev/null|tr -d '\r')" == 1 ]] && break
 kill -0 "$pid" || exit 1
 sleep 1
done
[[ "$(adb emu avd name|head -1|tr -d '\r')" == pixel-paywall ]]
ps -p "$pid" -o command=|grep -q "qemu-system-.* -avd pixel-paywall -read-only .* -port $port$"
adb root
adb wait-for-device
adb shell setprop debug.disable_screen_decorations true
adb shell pkill -f com.android.systemui || true
apk="$D/upgraded.apk"
test -f "$apk"
if ! adb install -r -t "$apk" > "$D/logs/$port.install" 2>&1; then
 grep -q INSTALL_FAILED_UPDATE_INCOMPATIBLE "$D/logs/$port.install" || exit 1
 ps -p "$pid" -o command=|grep -q "qemu-system-.* -avd pixel-paywall -read-only .* -port $port$"
 adb uninstall org.telegram.messenger.beta
 adb install -t "$apk"
fi
echo "$port ready"
touch "$D/workers/$port.ready"
wait "$pid"

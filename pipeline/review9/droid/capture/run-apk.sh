#!/bin/bash
set -euo pipefail
cd "$W"
apk=$1;port=$2;mode=$3;scale=$4;shift 4
case "$mode" in
  revised*) apk=effects2;;
  gal7*) apk=gallery;;
esac
for t in $(seq 1 160);do
 [[ -s pre/$apk.apk ]] && break
 sleep 1
done
[[ -s pre/$apk.apk ]] || { echo 'Missing APK';exit 1; }
source "$P/pipeline/tools/env.sh"
shasum -a 256 "pre/$apk.apk" > "$mode.binary.sha256"
serial="emulator-$port"
if ! adb -s "$serial" install -r -t "pre/$apk.apk" >"$mode.install.log" 2>&1; then
 # Replacing an old debug signature is safe only in this launcher's disposable
 # overlay. Verify the emulator's parent, exact port, name and read-only flag.
 cat "$mode.install.log"
 grep -q INSTALL_FAILED_UPDATE_INCOMPATIBLE "$mode.install.log" || exit 1
 [[ "${DEMO_AVD_OWNER:-}" =~ ^[1-9][0-9]*$ ]] || exit 1
 [[ "$port" =~ ^55[0-9][02468]$ ]] || exit 1
 [ "$(adb -s "$serial" emu avd name | head -1 | tr -d '\r')" = pixel-paywall ] || exit 1
 ps -axww -o ppid=,command= | awk -v owner="$DEMO_AVD_OWNER" -v port="$port" '
    $1==owner && /qemu-system-.* -avd pixel-paywall -read-only / && $0 ~ (" -port " port "( |$)") {found=1}
    END {exit !found}' || exit 1
 adb -s "$serial" uninstall org.telegram.messenger.beta
 adb -s "$serial" install -t "pre/$apk.apk"
fi
bash take.sh "$port" "$mode" "$scale" "$@"

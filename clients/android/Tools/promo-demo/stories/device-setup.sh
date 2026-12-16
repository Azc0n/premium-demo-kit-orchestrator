#!/usr/bin/env bash
# One-time (per emulator boot) device preparation for the promo demo:
# frozen status bar (09:41, full battery/signal, no notifications), no network, permissions granted,
# demo system properties, profile pushed. Safe to re-run.
#
#   Tools/promo-demo/stories/device-setup.sh [fast|slow] [profile-dir-name]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
source "$ROOT/Tools/promo-demo/android-env.sh"

NETWORK="${1:-fast}"
PROFILE_NAME="${2:-stories}"
SERIAL="${ANDROID_SERIAL:-emulator-5554}"
PKG="${PKG:-org.telegram.messenger.beta}"
A=(adb -s "$SERIAL")

"${A[@]}" wait-for-device
until [ "$("${A[@]}" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do sleep 2; done

# demo flag + options read by org.telegram.messenger.promodemo.PromoDemo at process start
"${A[@]}" shell setprop debug.tg.promo_demo "$PROFILE_NAME"
"${A[@]}" shell setprop debug.tg.promo_demo_network "$NETWORK"

# the profile (strings, avatars, media) is staged through /data/local/tmp and copied with run-as into the
# app's private files dir (files pushed into /sdcard/Android/data are not readable by the app on API 30+)
STAGE="/data/local/tmp/promo-demo/$PROFILE_NAME"
"${A[@]}" shell mkdir -p "$STAGE"
for item in "$HERE"/profile*.json "$HERE/avatars" "$HERE/media"; do
  [ -e "$item" ] && "${A[@]}" push --sync "$item" "$STAGE/" >/dev/null
done
"${A[@]}" shell chmod -R a+rX /data/local/tmp/promo-demo
"${A[@]}" shell run-as "$PKG" mkdir -p files/promo-demo
"${A[@]}" shell run-as "$PKG" cp -r "$STAGE" files/promo-demo/

# runtime permissions so no system dialog can appear
for p in android.permission.POST_NOTIFICATIONS android.permission.READ_MEDIA_IMAGES android.permission.READ_MEDIA_VIDEO; do
  "${A[@]}" shell pm grant "$PKG" "$p" 2>/dev/null || true
done

# device clock = the demo's "now" (profile "clock": date + time), so relative dates ("today at …", weekday
# names, "X minutes ago") render the same whenever the take is recorded. Needs `adb root` (works on the
# google_apis emulator image); silently skipped on devices that refuse it.
CLOCK="${DEMO_CLOCK:-$(python3 -c "
import json,sys,datetime
p=json.load(open('$HERE/${PROFILE_JSON:-profile.json}'))
c=p.get('clock') or {}
d=c.get('date','2026-10-27'); t=c.get('time','9:41 PM')
dt=datetime.datetime.strptime(d+' '+t.upper(),'%Y-%m-%d %I:%M %p') if ('AM' in t.upper() or 'PM' in t.upper()) else datetime.datetime.strptime(d+' '+t,'%Y-%m-%d %H:%M')
print(dt.strftime('%m%d%H%M%Y.%S'))
")}"
HHMM="${CLOCK:4:4}"   # status-bar time (SystemUI demo mode) = the same clock
if "${A[@]}" root >/dev/null 2>&1; then
  "${A[@]}" wait-for-device
  "${A[@]}" shell settings put global auto_time 0
  "${A[@]}" shell date "$CLOCK" >/dev/null 2>&1 || echo "warning: could not set the device clock"
fi

# frozen status bar via SystemUI demo mode
"${A[@]}" shell settings put global sysui_demo_allowed 1
d() { "${A[@]}" shell am broadcast -a com.android.systemui.demo "$@" >/dev/null; }
d -e command enter
d -e command clock -e hhmm "$HHMM"
d -e command battery -e level 100 -e plugged false
d -e command network -e wifi show -e level 4 -e fully true
d -e command network -e mobile show -e datatype none -e level 4
d -e command notifications -e visible false
d -e command status -e volume hide -e bluetooth hide -e location hide -e alarm hide -e sync hide -e eri hide -e mute hide -e speakerphone hide

# belt and braces: the app never talks to the network anyway (ConnectionsManager is stubbed)
"${A[@]}" shell svc wifi disable >/dev/null 2>&1 || true
"${A[@]}" shell svc data disable >/dev/null 2>&1 || true
# no animations scale surprises, no screen timeout while recording
"${A[@]}" shell settings put system screen_off_timeout 1800000
# slow-motion capture: every system animation N times slower (the app scales its own clocks via
# debug.tg.promo_demo_timescale); record.py speeds the capture up N times afterwards
TS="${TIME_SCALE:-$(python3 -c "import json;p=json.load(open('$HERE/${PROFILE_JSON:-profile.json}'));print((p.get('capture') or {}).get('timeScale',1))")}"
"${A[@]}" shell setprop debug.tg.promo_demo_timescale "$TS"
"${A[@]}" shell settings put global window_animation_scale "$TS"
"${A[@]}" shell settings put global transition_animation_scale "$TS"
"${A[@]}" shell settings put global animator_duration_scale "$TS"
echo "device ready: network=$NETWORK profile=$PROFILE_NAME timeScale=$TS"

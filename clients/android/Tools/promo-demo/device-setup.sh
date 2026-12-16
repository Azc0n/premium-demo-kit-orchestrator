#!/usr/bin/env bash
# Device preparation for a promo-demo profile folder (any demo: qr, ...): frozen status bar (the profile's clock,
# full battery and signal, no notifications), no network, permissions granted, the demo system properties, the
# profile folder copied into the app's private files dir, the device clock and the animation scales set. Safe to
# re-run before every take.
#
#   Tools/promo-demo/device-setup.sh <profile-dir> [fast|slow]
#
# <profile-dir> holds profile.json (+ translated profile.<lang>.json) and the files it references; it is pushed as
# files/promo-demo/<dir name>/ and the app reads it by that name (debug.tg.promo_demo=<dir name>).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
source "$ROOT/Tools/promo-demo/android-env.sh"

PROFILE_DIR="$(cd "${1:?usage: device-setup.sh <profile-dir> [fast|slow]}" && pwd)"
NETWORK="${2:-fast}"
NAME="$(basename "$PROFILE_DIR")"
PROFILE_JSON="${PROFILE_JSON:-profile.json}"
SERIAL="${ANDROID_SERIAL:-emulator-5556}"
PKG="${PKG:-org.telegram.messenger.beta}"
A=(adb -s "$SERIAL")

"${A[@]}" wait-for-device
until [ "$("${A[@]}" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do sleep 2; done

"${A[@]}" shell setprop debug.tg.promo_demo "$NAME"
"${A[@]}" shell setprop debug.tg.promo_demo_network "$NETWORK"

# staged through /data/local/tmp and copied with run-as (files pushed into /sdcard/Android/data are not readable by
# the app on API 30+); scripts, takes and clips stay on the Mac
STAGE="/data/local/tmp/promo-demo/$NAME"
"${A[@]}" shell rm -rf "$STAGE"
"${A[@]}" shell mkdir -p "$STAGE"
for item in "$PROFILE_DIR"/*; do
  case "$(basename "$item")" in
    clips|out|gallery|*.py|*.sh|README*.md|__pycache__|.DS_Store) continue ;;   # an article's markdown is data; out/ holds takes
    drafts|drafts-*|android-take*|delivered*) continue ;;   # host-only take archives (message_privacy/drafts: 763 MB filled /data on 11-15)
  esac
  "${A[@]}" push --sync "$item" "$STAGE/" >/dev/null
done
"${A[@]}" shell chmod -R a+rX /data/local/tmp/promo-demo
"${A[@]}" shell run-as "$PKG" rm -rf "files/promo-demo/$NAME"
"${A[@]}" shell run-as "$PKG" mkdir -p files/promo-demo
"${A[@]}" shell run-as "$PKG" cp -r "$STAGE" files/promo-demo/

# runtime permissions so no system dialog can appear
for p in android.permission.POST_NOTIFICATIONS android.permission.READ_MEDIA_IMAGES android.permission.READ_MEDIA_VIDEO android.permission.CAMERA; do
  "${A[@]}" shell pm grant "$PKG" "$p" 2>/dev/null || true
done
# a profile's "devicePermissions" (todo: READ_CONTACTS / READ_MEDIA_AUDIO, else the attach bar badges Contact and Music)
for p in $(python3 -c "import json;print(' '.join(json.load(open('$PROFILE_DIR/$PROFILE_JSON')).get('devicePermissions',[])))"); do
  "${A[@]}" shell pm grant "$PKG" "$p" 2>/dev/null || true
done

# the device clock = the demo's "now" (needs `adb root`, fine on the google_apis image)
CLOCK="${DEMO_CLOCK:-$(python3 -c "
import json,datetime
p=json.load(open('$PROFILE_DIR/$PROFILE_JSON'))
c=p.get('clock') or {}
d=c.get('date','2026-10-27'); t=c.get('time','10:30 PM')
dt=datetime.datetime.strptime(d+' '+t.upper(),'%Y-%m-%d %I:%M %p') if ('AM' in t.upper() or 'PM' in t.upper()) else datetime.datetime.strptime(d+' '+t,'%Y-%m-%d %H:%M')
print(dt.strftime('%m%d%H%M%Y.%S'))
")}"
HHMM="${CLOCK:4:4}"
# optional: the device's timezone (clock.timezone, an IANA id; `date` below is local time in it) and the hour format
# (clock.hourFormat "12" | "24"; unset = the locale's own), both before the clock is set
read -r TZ_ID HOUR_FORMAT <<< "$(python3 -c "
import json
p=json.load(open('$PROFILE_DIR/$PROFILE_JSON'))
c=p.get('clock') or {}
print(c.get('timezone','-'), str(c.get('hourFormat','-')))
")"
if "${A[@]}" root >/dev/null 2>&1; then
  "${A[@]}" wait-for-device
  "${A[@]}" shell settings put global auto_time 0
  if [ "$TZ_ID" != "-" ]; then
    "${A[@]}" shell settings put global auto_time_zone 0
    "${A[@]}" shell setprop persist.sys.timezone "$TZ_ID" || echo "warning: could not set the device timezone"
  fi
  if [ "$HOUR_FORMAT" != "-" ]; then
    "${A[@]}" shell settings put system time_12_24 "$HOUR_FORMAT"
  fi
  "${A[@]}" shell date "$CLOCK" >/dev/null 2>&1 || echo "warning: could not set the device clock"
fi

# no privacy chips (the green microphone / camera indicator) in a take: voice_to_text records with the microphone
"${A[@]}" shell device_config put privacy camera_mic_icons_enabled false >/dev/null 2>&1 || true
"${A[@]}" shell device_config put privacy location_indicators_enabled false >/dev/null 2>&1 || true
# frozen status bar (SystemUI demo mode)
"${A[@]}" shell settings put global sysui_demo_allowed 1
d() { "${A[@]}" shell am broadcast -a com.android.systemui.demo "$@" >/dev/null; }
d -e command enter
d -e command clock -e hhmm "$HHMM"
d -e command battery -e level 100 -e plugged false
# only the time, Wi-Fi and the battery (no cellular bars, no SIM / airplane icons)
d -e command network -e wifi show -e level 4 -e fully true
d -e command network -e mobile hide
d -e command network -e nosim hide
d -e command network -e airplane hide
d -e command notifications -e visible false
d -e command status -e volume hide -e bluetooth hide -e location hide -e alarm hide -e sync hide -e eri hide -e mute hide -e speakerphone hide

# the app never talks to the network in demo mode anyway (ConnectionsManager is stubbed)
"${A[@]}" shell svc wifi disable >/dev/null 2>&1 || true
"${A[@]}" shell svc data disable >/dev/null 2>&1 || true
"${A[@]}" shell settings put system screen_off_timeout 1800000

# slow-motion capture: system animations timeScale times slower; the app scales its own clocks
TS="${TIME_SCALE:-$(python3 -c "import json;p=json.load(open('$PROFILE_DIR/$PROFILE_JSON'));print((p.get('capture') or {}).get('timeScale',1))")}"
"${A[@]}" shell setprop debug.tg.promo_demo_timescale "$TS"
"${A[@]}" shell settings put global window_animation_scale "$TS"
"${A[@]}" shell settings put global transition_animation_scale "$TS"
"${A[@]}" shell settings put global animator_duration_scale "$TS"
echo "device ready: profile=$NAME ($PROFILE_JSON) network=$NETWORK timeScale=$TS serial=$SERIAL"

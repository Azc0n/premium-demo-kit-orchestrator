#!/bin/bash
# 2026-11-15 ~07:30: after the iOS chain: Android build s2_43 (21 saved_tags: the author line predicate accepts the self
# chat; 23 no_ads: video file-DB type, channel wallpaper) with the emulator booting -> 21 and 23 Android takes + finish
# -> 22 Android re-take (verify blip at f516) + finish.
P="@PROJECT@"; L="$P/pipeline/logs"; PY="$P/pipeline/.venv/bin/python3"; T="$P/pipeline/tools"
while pgrep -f "[i]os_take.sh|[r]ecord_ios.sh" >/dev/null; do sleep 5; done
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560; source Tools/promo-demo/android-env.sh >/dev/null 2>&1
echo "== build + emulator $(date +%H:%M:%S)"
( ./gradlew -q -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug > "$L/and_build_s2_43.log" 2>&1; echo "build exit $?" >> "$L/and_build_s2_43.log" ) &
"$T/emu_up.sh" "$L" | tail -2
wait
tail -1 "$L/and_build_s2_43.log"; grep -q "build exit 0" "$L/and_build_s2_43.log" || { echo "BUILD FAILED"; tail -20 "$L/and_build_s2_43.log"; exit 1; }
rec() { f="$1"; lg="$2"; shift 2; xcrun simctl terminate 49119614-B083-47F3-A2D2-D0091AE51978 ph.telegra.Telegraph 2>/dev/null
  "$T/rec_guard.sh" "$L/$lg.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$P/pipeline/clips/$f" --lang en --retries 2 "$@" > /dev/null 2>&1
  echo "== $f ($lg) record exit $? at $(date +%H:%M:%S)"; grep -v "non monotonically" "$L/$lg.log" | grep -E "rejected|holds in motion;|all checks|\[FAIL\]|seam:" | tail -4; }
fin() { f="$1"; lg="$2"; shift 2; C="$P/pipeline/clips/$f"; SB=""; [[ " $* " == *" --region top "* ]] && SB="--status-bar android"
  "$PY" "$T/finish_clip.py" finish --in "$C/out/$f.android.en.cut.mov" --out "$C/out/$f.android.en.mp4" --taps "$C/out/$f.android.en.taps.json" "$@" > "$L/$lg.finish.log" 2>&1
  "$PY" "$T/finish_clip.py" verify --in "$C/out/$f.android.en.mp4" --loop $SB --taps "$C/out/$f.android.en.taps.json" --sheet "$C/out/$f.android.en.mp4.contact.png" > "$L/$lg.verify.log" 2>&1
  echo "== $f finished $(date +%H:%M:%S)"; grep -E "\[FAIL\]|all checks" "$L/$lg.verify.log" | tail -3; }
rec saved_tags s2r_saved_tags --profile profile.android.json --seam none --skip-finish; fin saved_tags s2r_saved_tags --region top --frames 601 --seam force
rec no_ads s2r_no_ads --profile profile.android.json --seam none --skip-finish; fin no_ads s2r_no_ads --region bottom --frames 280 --dissolve-to-start 12 --seam force --allow-seam
# 22 re-take into a side folder of out/: keep the delivered take's files
C="$P/pipeline/clips/pm_noforwards"; K="$C/out/take2-0722"; mkdir -p "$K"
cp -p "$C"/out/pm_noforwards.android.en.{mp4,mp4.contact.png,taps.json,take.json,log} "$K/" 2>/dev/null
rec pm_noforwards s2r_pm_noforwards --profile profile.android.json --seam none --skip-finish
cd "$C" && "$PY" "$P/pipeline/stage2/pm_noforwards/android/tools/check_take.py" out/pm_noforwards.android.en.cut.mov 2>&1 | tail -6
cp -p "$K/pm_noforwards.android.en.taps.json" out/pm_noforwards.android.en.taps.json
"$PY" ../../tools/finish_clip.py scene --in out/pm_noforwards.android.en.cut.mov --out out/pm_noforwards.android.en.composed.mkv --still 632 --status-frame 100 --status-height 40 --frames 780 > "$L/pn_and_s2_3.finish.log" 2>&1 && \
"$PY" ../../tools/finish_clip.py finish --in out/pm_noforwards.android.en.composed.mkv --out out/pm_noforwards.android.en.mp4 --region top --frames 780 --taps out/pm_noforwards.android.en.taps.json --dissolve-to-start 12 --seam force >> "$L/pn_and_s2_3.finish.log" 2>&1 && \
"$PY" ../../tools/finish_clip.py verify --in out/pm_noforwards.android.en.mp4 --loop --status-bar android --taps out/pm_noforwards.android.en.taps.json --sheet out/pm_noforwards.android.en.mp4.contact.png > "$L/pn_and_s2_3.verify" 2>&1
echo "== 22 re-take finish exit $? $(date +%H:%M:%S)"; grep -E "FAIL|all checks" "$L/pn_and_s2_3.verify" | head -5

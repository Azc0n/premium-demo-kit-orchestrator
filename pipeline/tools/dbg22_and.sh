#!/bin/zsh
# 2026-11-15 ~07:20: 22 Android diagnostic take (DBG22 logs of the popup rows during the collapse) + check_take.
P="@PROJECT@"
L="$P/pipeline/logs"
T="$P/pipeline/tools"
C="$P/pipeline/clips/pm_noforwards"
PY="$P/pipeline/.venv/bin/python3"
cd "$P/tmessages-beta-private" || exit 1
export ANDROID_SERIAL=emulator-5560
source Tools/promo-demo/android-env.sh >/dev/null 2>&1
adb logcat -c
"$T/rec_guard.sh" "$L/s2_pm_noforwards_and_dbg.log" 900 -- .scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "$C" --profile profile.android.json --lang en --retries 2 --seam none --skip-finish > /dev/null 2>&1
echo "== 22 android record exit $? $(date +%H:%M:%S)"
grep -v "non monotonically" "$L/s2_pm_noforwards_and_dbg.log" | grep -E "rejected|holds in motion;" | tail -3
adb logcat -d -s PromoDemoNoForwards:I > "$L/s2_pm_noforwards_dbg22.logcat" 2>&1
grep -c DBG22 "$L/s2_pm_noforwards_dbg22.logcat"
cd "$C" && "$PY" "$P/pipeline/stage2/pm_noforwards/android/tools/check_take.py" out/pm_noforwards.android.en.cut.mov 2>&1 | tail -6

#!/bin/zsh
set -eu
P="${0:A:h}"
R="${P:h:h:h}"
export ANDROID_SERIAL=emulator-5588
source "$R/.local/current/pipeline/tools/env.sh"
export W="$R/.local/create13/gifts"
apk="$W/android/TMessagesProj_App/build/outputs/apk/afat/debug/app.apk"
adb install -r -t "$apk"
if [[ "$1" == gifts ]]; then
    zsh "$P/tabs.sh" roller
else
    d="$R/.local/create13/status/avd/emoji_status"
    "$R/.venv/bin/python" -u "$PAYWALL_PIPELINE/review5-android/record.py" "$d" --profile profile.android.json --lang en --no-install --skip-finish --max-load 500 --retries 0 >"$W/status-record.log" 2>&1
    "$R/.venv/bin/python" -u "$PAYWALL_PIPELINE/review5-android/normalize.py" "$d/out/emoji_status.android.en.take.json" >"$W/status-fit.log" 2>&1
fi

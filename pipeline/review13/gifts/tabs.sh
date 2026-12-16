#!/bin/zsh
set -eu
R="${0:A:h:h:h:h}"
source "$R/.local/current/pipeline/tools/env.sh"
export W="$R/.local/create13/gifts"
mkdir -p "$W/tmp"
for id in "$@";do
 dir="$W/$id/gifts"
 "$R/.venv/bin/python" -u "$PAYWALL_PIPELINE/review5-android/record.py" "$dir" --profile profile.android.json --lang en --no-install --skip-finish --max-load 500 --retries 0 >"$W/$id-record.log" 2>&1
 "$R/.venv/bin/python" -u "$PAYWALL_PIPELINE/review5-android/normalize.py" "$dir/out/gifts.android.en.take.json" >"$W/$id-fit.log" 2>&1
done

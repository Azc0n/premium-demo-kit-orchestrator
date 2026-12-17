#!/bin/bash
# Capture all locales with the project's dedicated simulator and Pixel AVD.
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
    ""|--check) ;;
    *) echo "Usage: ./render.sh [--check]" >&2; exit 2 ;;
esac
if [[ $# -gt 1 ]]; then echo "Usage: ./render.sh [--check]" >&2; exit 2; fi

P=pipeline/localize14
export PYTHONDONTWRITEBYTECODE=1
if [[ ! -x .venv/bin/python ]]; then
    python_bin=$(command -v python3.9 || command -v python3)
    "$python_bin" -m venv .venv
fi
source .venv/bin/activate
python -m pip install -r "$P/requirements.txt"
python tools/prepare.py --hashes --check
if [[ "${1:-}" == --check ]]; then
    python "$P/rebuild.py" prepare --offline
    python "$P/rebuild.py" plan | tail -1
    exit 0
fi

python "$P/rebuild.py" prepare
python "$P/ios/build_simulator.py"
python "$P/ios/rebuild.py" device --ipa clients/ios/bazel-bin/Telegram/Telegram.ipa
python "$P/ios/rebuild.py" references
python "$P/android/rebuild.py" build

# Do not shut down an emulator that was already running.
ready=.local/locale14/android/workers/5582.ready
already_running=0
if [[ -f "$ready" ]]; then already_running=1; fi
python "$P/android/rebuild.py" start --port 5582
if [[ "$already_running" == 0 ]]; then
    trap 'python "$P/android/rebuild.py" stop --port 5582' EXIT
fi
python "$P/rebuild.py" run --port 5582 --decode

base="${PREMIUM_PROJECT:-.local/output}"
if [[ -e "$base/Final-17" ]]; then
    python "$P/group_delivery.py" "$base/Review-17" "$base/Final-17" --verify
else
    python "$P/group_delivery.py" "$base/Review-17" "$base/Final-17"
fi

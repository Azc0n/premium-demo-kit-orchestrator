#!/bin/bash
# Capture all locales with the project's dedicated simulator and Pixel AVD.
set -euo pipefail
cd "$(dirname "$0")"
usage() { echo "Usage: ./render.sh [--ios FEATURE [--lang all]] [--check]" >&2; exit 2; }
ios_scene=""
ios_lang=en
if [[ "${1:-}" == --ios ]]; then
    [[ "${2:-}" =~ ^[a-z][a-z0-9_]*$ ]] || usage
    ios_scene="$2"
    shift 2
    if [[ "${1:-}" == --lang ]]; then
        [[ "${2:-}" == all && "$ios_scene" != all ]] || usage
        ios_lang=all
        shift 2
    fi
fi
if [[ $# -gt 1 || ( $# -eq 1 && "${1:-}" != --check ) ]]; then usage; fi

P=pipeline/localize14
export PYTHONDONTWRITEBYTECODE=1
if [[ ! -x .venv/bin/python ]]; then
    python_bin=$(command -v python3.9 || command -v python3)
    "$python_bin" -m venv .venv
fi
source .venv/bin/activate
python -m pip install -r "$P/requirements.txt"
python tools/prepare.py --hashes --check
if [[ -n "$ios_scene" ]]; then
    # Same compiler and simulator path as the manually directed review takes.
    # Never overwrite the English set or the artist's takes.
    python "$P/rebuild.py" prepare --platform ios
    python "$P/ios/tests/check_scenarios.py" --lang "$ios_lang" --directed --scene "$ios_scene"
    if [[ "${1:-}" == --check ]]; then exit 0; fi
    python "$P/ios/build_simulator.py" --jobs 3
    python "$P/ios/rebuild.py" device --device 1 --ipa clients/ios/bazel-bin/Telegram/Telegram.ipa
    output="$PWD/outputs/Directed-iOS/$ios_scene.mp4"
    if [[ "$ios_lang" == all ]]; then output="$PWD/outputs/Localized-iOS/$ios_scene"; fi
    python "$P/ios/continuous.py" --lang "$ios_lang" --directed --scene "$ios_scene" \
        --device 1 --capture-codec hevc --retakes 3 \
        --workspace "$PWD/.local/locale14/ios/directed" \
        --output "$output"
    exit 0
fi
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

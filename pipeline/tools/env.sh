# Source the expanded copy after running tools/prepare.py.
export PW="@PROJECT@"
export PAYWALL_PIPELINE="$PW/pipeline"
export PATH="$PW/pipeline/.venv/bin:$PW/pipeline/bin:$PATH"
export BAZEL_USER_ROOT="${BAZEL_USER_ROOT:-$HOME/telegram-bazel-root}"
if [ -f "$PW/tmessages-beta-private/Tools/promo-demo/android-env.sh" ]; then
    source "$PW/tmessages-beta-private/Tools/promo-demo/android-env.sh"
fi
if [ -f "$PW/pipeline/tools/sim-udid.txt" ]; then
    export DEMO_UDID="$(tr -d '[:space:]' < "$PW/pipeline/tools/sim-udid.txt")"
fi

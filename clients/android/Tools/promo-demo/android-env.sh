# Source this file before launching the promo demo scripts. Set ND_TOOLCHAIN
# to the local toolchain root or provide the Android and JDK paths directly.
if [ -n "${BASH_SOURCE[0]:-}" ]; then
    _promo_script="${BASH_SOURCE[0]}"
elif [ -n "${ZSH_VERSION:-}" ]; then
    _promo_script="${(%):-%x}"
else
    _promo_script="Tools/promo-demo/android-env.sh"
fi
_promo_root="$(cd "$(dirname "$_promo_script")/../.." && pwd -P)"
export PAYWALL_PIPELINE="${PAYWALL_PIPELINE:-$(cd "$_promo_root/../.." && pwd -P)/pipeline}"
if [ -n "${ND_TOOLCHAIN:-}" ]; then
    export JAVA_HOME="${JAVA_HOME:-$ND_TOOLCHAIN/jdk17/Contents/Home}"
    export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$ND_TOOLCHAIN/android-sdk}}"
    export ANDROID_AVD_HOME="${ANDROID_AVD_HOME:-$ND_TOOLCHAIN/avd}"
fi
export JAVA_HOME="${JAVA_HOME:-$(/usr/libexec/java_home -v 17 2>/dev/null || true)}"
export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Library/Android/sdk}}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_NDK_HOME="${ANDROID_NDK_HOME:-$ANDROID_HOME/ndk/27.2.12479018}"
export ANDROID_AVD_HOME="${ANDROID_AVD_HOME:-$HOME/.android/avd}"
export ANDROID_SERIAL="${ANDROID_SERIAL:-emulator-5560}"
export PATH="${JAVA_HOME:+$JAVA_HOME/bin:}$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PAYWALL_PIPELINE/bin:$PATH"
export JOBS="${JOBS:-8}"
export GRADLE_OPTS="${GRADLE_OPTS:--Dorg.gradle.workers.max=$JOBS}"
unset _promo_script _promo_root

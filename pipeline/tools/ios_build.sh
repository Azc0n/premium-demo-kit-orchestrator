#!/bin/zsh
# ios_build.sh <log>: the release_sim_arm64 build of telegram-ios-master (the deliverable iOS build)
# 2026-11-25 (new Mac): bazel user root must be a path WITHOUT spaces (opus/libvpx/dav1d genrules break otherwise).
set -u
cd "@PROJECT@/telegram-ios-master"
python3 build-system/Make/Make.py --overrideXcodeVersion --bazelUserRoot "${BAZEL_USER_ROOT:-@HOME@/telegram-bazel-root}" --cacheDir ~/telegram-bazel-cache build --continueOnError --configurationPath "${IOS_CONFIG:?}" --codesigningInformationPath "${IOS_SIGNING:?}" --buildNumber=1 --configuration=release_sim_arm64 > "$1" 2>&1
rc=$?; echo "build exit $rc"; grep -nE "error:|: error|Build completed|Build did NOT" "$1" | tail -n 20 | cut -c1-240; exit $rc

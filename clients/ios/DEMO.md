# iOS Simulator demo client

Use [`./render.sh`](../../README.md) from the repository root for current captures. Use a dedicated simulator. The launcher prepares its own demo configuration.

This Telegram 13.5.1 snapshot comes from `peter-iakovlev/telegram-ios` on GitLab, revision `bbe92758dcd4cdb962a366e80d9f6bea403cea05`. [SNAPSHOT.json](SNAPSHOT.json) lists the integration changes. The `--wallet-demo` launch argument enables local Postbox history, native chat and settings controllers, and Profile v2. [Legacy Review 5](../../pipeline/review5-ios/README.md) used Telegram 13.2, so layouts can differ. See the [demo internals](docs/promo-demos.md).

## Manual simulator build

Use Apple silicon, Python 3 and the [pinned tools](versions.json). Keep the Bazel path free of spaces. The first build may download dependencies. Configure `IOS_CONFIG` and `IOS_SIGNING` using the [client guide](README.md) and [configuration template](build-system/template_minimal_development_configuration.json). Run from `clients/ios`.

```sh
python3 build-system/Make/Make.py \
  --overrideXcodeVersion \
  --bazelUserRoot "${BAZEL_USER_ROOT:-$HOME/telegram-bazel-root}" \
  --cacheDir "$HOME/telegram-bazel-cache" \
  build --configurationPath "${IOS_CONFIG:?}" \
  --codesigningInformationPath "${IOS_SIGNING:?}" \
  --buildNumber=1 --configuration=release_sim_arm64
```

The client specifies Xcode 27.1. The override supports the tested 27.2 setup. Capture requires FFmpeg and ffprobe. For legacy scripts set `DEMO_UDID` and, for a custom bundle, `DEMO_BUNDLE_ID`.

The snapshot excludes production signing and service credentials. It uses `tgcalls` revision `9437d612ae67620d25ae5cbd96c91ed0f831ed5a` without the outgoing video resolution setter. TDLib tests are disabled. Only host tests need the optional [speech models](third-party/tinyasr/models.lock.json). Restore them with `python3 third-party/tinyasr/restore-models.py` and verify with `--check`.

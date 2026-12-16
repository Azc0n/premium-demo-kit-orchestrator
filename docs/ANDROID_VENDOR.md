# Android build dependencies

The [current renderer](../README.md) uses [android-vendor.zip](../dependencies/android-vendor.zip) for Telegram 13.4.7, build 7432. The archive includes Media3, JLaTeXMath, CMake files, headers and arm64 libraries. The [bootstrap script](../pipeline/localize14/android/bootstrap.py) checks the [archive hash](android-vendor.zip.sha256) and verifies 8,894 dependencies plus two local Gradle files.

To unpack and check the inputs from the repository root, run `python pipeline/localize14/rebuild.py prepare --offline --platform android`. Omit `--offline` to configure the SDK.

The [demo manifest](../clients/android/dependencies.demo.tsv) overrides two [upstream checksums](../clients/android/dependencies.tsv) after removal of a local Rust cache path and a sample key in a header comment. See the [client notes](../clients/android/README.md) for source attribution and manual builds.

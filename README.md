# Telegram Premium demos

Render 32 demos in 20 languages for iOS and Android (1,280 MP4s at 60 fps).

**Requires** an Apple silicon Mac, Python 3.9, [Xcode and Metal](pipeline/localize14/ios/README.md), [JDK 17 and Android SDK tools](pipeline/localize14/android/README.md), FFmpeg with x264 and several hundred GB free.

Clone into a path without spaces. Run from the repository root.

```sh
./render.sh
```

[Review](pipeline/localize14/README.md) at `.local/output/Review-16/index.html`. Verified exports go to `.local/output/Final-16/`.

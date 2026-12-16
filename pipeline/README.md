# Premium paywall clips — remake pipeline

Cross-platform tooling, storyboards and requirements for remaking the Premium paywall feature demos
(`premium_promo_videos/`) from the real apps (`telegram-ios-master`, `tmessages-beta-private`) in their current design.

- `storyboards/` — frame-exact storyboards of every existing clip (iOS + Android), the source of truth for each remake.
- `tools/` — `finish_clip.py` (crop/scale/tap-overlay/encode/verify to 780×1170 @ 60 fps) and helpers.
- `clips/<feature>/` — per-clip profile JSON, script, taps and notes, per platform and language.
- `docs/` — asset list, final-version requirements, hand-over for the translation runs.

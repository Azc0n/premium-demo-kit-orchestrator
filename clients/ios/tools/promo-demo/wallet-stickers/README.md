# Money: gifts as card stickers

Screen recording for the blog (no bezel, no tap markers). Current version:
`telegram-money-card-stickers-screen-v2.mp4`, 1206×2622, 60 fps, 16.1 s, from `takes/take9.mp4`
(1.5–17.6 s). `telegram-money-card-stickers-screen.mp4` is the first iteration (old gift set).

Gifts (`assets/`, built with `../qr-studio/fetch_assets.py` from t.me/nft links; the gram.org links resolve
through toncenter's `nft/items` to `nft.fragment.com/gift/<slug>.json`): Plush Pepe #2133 (Midas Pepe on
Onyx Black, the card colour), Easter Egg #89633 and #63440, Evil Eye #62468 and #1160, Durov's Cap #1704.

Launch: `DEMO_UDID=… ../relaunch.sh --profile profile.json --qr-assets assets`, then Settings ▸ Money ▸
Collectibles. `gestures.py` prints every gesture of the take for the simulator MCP (`touch2_path`, and
`touch_path` for the diamond). The opening gift animations are started with
`xcrun simctl spawn $DEMO_UDID notifyutil -p ph.telegra.demo.playGifts` right after recording starts.

Gesture moments in the v2 clip (finger down):

| Time | Gesture |
|---|---|
| 0.4 s | all six gifts play their animation once (no touch) |
| 2.9 s | long-press Plush Pepe, menu opens |
| 4.55 s | tap Apply Color: the card turns Onyx Black, Pepe flies onto it |
| 5.75 s | two fingers: Easter Egg #89633 between Pepe's legs, shrunk and turned upside down |
| 6.8 s | two fingers: Easter Egg #63440 next to it, upside down |
| 7.45 s | two fingers on Pepe on the card: arc up-left turning, back down upright on the eggs, enlarged |
| 9.25 s | two fingers: Evil Eye #62468 onto Pepe's head, shrunk |
| 10.3 s | two fingers: Evil Eye #1160 next to it, shrunk and turned |
| 11.3 s | two fingers: Durov's Cap on top |
| 13.4 s | touch the diamond left of the balance and flick right at once: it spins fast |

Drags hold 0.3 s before moving and move for ~0.55 s (Pepe ~0.8 s). The clip ends at 16.1 s, once the diamond settles.

The composition is the Figma frame "Frame 1630557489" (file iPhone Duo, node 27:1870): `gestures.py` maps each
layer's centre, size and rotation onto the card with Pepe at the app's maximum scale (1.1). The eyes and eggs
then need 0.275, below the app's 0.384 minimum, so demo mode lowers `CardSticker.minimumScale` to 0.24.

In demo mode the gift menu opens 0.2 s after a gift is picked up, and only if it has not moved
(`WalletGiftStickerCoordinator`), so drags never flash it while a long press still opens it.

## iPhone Duo

`gestures.py duo-outer` (and `duo-inner` once measured) maps the same composition onto that screen's card: every
target is a fraction of the card rect, so only the card, tile and diamond coordinates differ per device.

- **Outer (cover) screen**: `telegram-money-card-stickers-duo-outer.mp4`, 1398×2034, 60 fps, 14.6 s, from
  `takes/duo-outer2.mp4` (1.5–16.1 s), recorded folded with `DEMO_DISPLAY=<1398-wide port>`. The Duo boots in dark
  appearance; `xcrun simctl ui <udid> appearance light` first. Apply Color sits at (119, 559) pt there.
  Gesture moments (finger down): animations 0.4 s, long-press 3.3 s, Apply Color 4.6 s, eggs 5.5 / 6.4 s,
  Pepe 7.1 s, eyes 8.5 / 9.4 s, cap 10.3 s, diamond 11.9 s.
- **Inner screen, landscape**: `telegram-money-card-stickers-duo-inner.mp4`, 2852×2006, 60 fps, 15.0 s, from
  `takes/duo-inner2.mp4` (1.5–16.5 s; re-recorded with James's photo avatar, visible in the Settings column), unfolded and turned landscape (simulator MCP `rotate`), recorded with
  `DEMO_DISPLAY=<2007-wide port>`. The wallet is the right column of the split view (`gestures.py duo-inner`);
  Apply Color sits at (538, 566) pt. Landscape capture had only 5 short gaps (max 48 ms), unlike the stuttering
  portrait capture. Gesture moments (finger down): animations 0.4 s, long-press 1.9 s, Apply Color 3.1 s,
  eggs 5.5 / 6.4 s, Pepe 7.1 s, eyes 8.5 / 9.4 s, cap 10.3 s, diamond 11.8 s.

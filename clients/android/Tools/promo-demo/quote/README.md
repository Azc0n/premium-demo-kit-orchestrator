# Android "Quote Replies, Now in Articles" clip (after the iOS clip)

A screen-only loop of the real 13.1.1 app in the offline demo mode (no network, no real account, never a test DC):
Emma's article (a rich message), a long press that selects the message, a long press on "Launch" in its table,
the selection's end handle dragged past the 🎉, Quote in the selection toolbar, the reply panel with the quote,
"Love this part! 🙌" rolling into the composer, Send, the reply landing (clock, then check), a tap on the reply's
header, the chat scrolling back to the quoted cell and highlighting it. The last frame is the first, so the clip
loops. The iOS reference is `telegram-ios-master/Tools/promo-demo/quote-replies` (same contact, article, phrase,
reply and beats). Titles are added in the edit, not here.

| File (`clips/`, not in git) | What it is |
|---|---|
| `quote-replies.mp4` | the whole Pixel screen, 1280×2856, 480 frames at a constant 60 fps (8.0 s), H.264, loops |
| `quote-replies-1280x1900.mp4` | the same frames cropped to the top 1280×1900 (the iOS clip's 402×597 pt proportions): the part the edit keeps |
| `quote-replies-raw.webm` | the raw 5× slow-motion take it was cut from (the emulator's host recorder, real capture timestamps) |
| `quote-replies-first.png`, `-last.png` | the clip's first and last frames (identical) |
| `quote-replies-log.txt` | the app's demo log of the take: every beat, the point it touched, the article's geometry at both ends |

## Re-record (one command)

```bash
python3 Tools/promo-demo/quote/record.py
```

It installs the debug build (`./gradlew -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug`;
`--no-install` keeps the installed one), prepares the emulator `pixel10pro-131` (`emulator-5556`; status bar 10:30 with
only the time, Wi-Fi and the battery, no network, the clock, the animation scales), starts the app in demo mode,
opens Emma's chat at the quote, plays an unrecorded warm-up selection, sets the clock to 10:30 PM again, records the
take while the app plays the choreography itself (`autopilot.scenarios.quote` in `profile.json`, real touch events
on named points), speeds it up 5× with real frames only, cuts the loop and checks it (below). It exits with an error
when a check fails (after `--retries` new takes); record again then (a busy Mac drops emulator frames: start it when
`uptime`'s 1-minute load is under ~25). `--reencode` rebuilds the clips from the kept raw take.

## The beats (seconds of the clip)

| | iOS clip | this clip |
|---|---|---|
| the hold opens the menu (iOS) / selects the message (Android) | 0.6 | 0.6 (long press on "Launch") |
| "Launch" selected | 1.45 | 1.38 (second long press: word, handles; the toolbar when the finger lifts) |
| the end knob / handle dragged past the 🎉 | 1.75–2.25 | 1.75–2.25 (with the system magnifier) |
| Quote | 2.6 | 2.6 (Copy · Quote · Select all) |
| the reply panel with the quote | ~3.3 | ~2.9 ("Reply to quote by Emma Torreaux") |
| "Love this part! 🙌" rolls in | 3.55–4.65 | 3.55–4.3 |
| Send; the reply lands (clock, then check) | 4.95; ~5.4 | 4.95; ~5.3, check ~5.6 |
| tap on the reply's header | 5.9 | 5.9 |
| back at the cell, highlighted | ~6.4, until ~7.4 | ~6.2, until ~7.7 |
| still, the first frame again | to 8.0 | to 8.0 |

## What is demo-only

Everything on screen is the app's own code path: the article is a rich message made from `article.md` by the app's
markdown converter (`MarkdownParser`, as for a markdown file opened in a chat), the long presses are the app's
message selection and text selection (handles, magnifier, the floating toolbar), Quote fills the reply panel, Send
sends with the app's own animation, the reply header's tap is the app's navigation to a quote with its highlight.
Demo-only, only with the profile's `quote` section (`PromoDemoQuote`):

- **The crop line.** The chat lays out as if an in-app keyboard filled the screen below `usefulHeight` (1900 px,
  the iOS clip's proportions; the space the emoji panel would take), so the composer sits on the crop line and every
  beat plays above it. Below the line the full-screen clip shows an empty keyboard panel; the chat list is clipped
  there as at a keyboard's top, so the panel looks the same at both ends of the loop. Remove `usefulHeight` for a
  full-screen layout.
- **No keyboard.** Quote does not open the keyboard and the field never shows a caret. The reply rolls in one
  character after another, each rising into place while it fades in (`rollInMs`, `rollInRiseDp`).
- **The send is confirmed locally** `confirmMs` (0.3 s) after Send, as the server's answer would (clock, then check).
- **The wallpaper stays where it is** when the reply is sent (`stillBackground`): the app moves the gradient to its
  next position on every sent message, and the loop's last frame would show another background.
- **The quote highlight stays 1.2 s** (`highlightMs`) instead of the app's 2.5 s, as in the iOS clip, so the clip
  fits 8 s; **the navigation puts the quoted line at `quoteLine`** (a fraction of the useful height) instead of the
  app's half screen, which would be 70 % of the screen with the keyboard space, below the crop line.
- **The chat opens at the quote** with the reply header's own navigation (`ChatActivity.promoDemoScrollToQuote`),
  so the last frame (after the reply's navigation) is the first.
- **No quick-reactions bubble** next to the selected message (`hideSelectionReactions`; the user, 2026-10-28):
  the offline account has no reactions, so the bubble would show only its expand button. It floats on its own over
  the chat, so nothing moves into its place.
- **The warm-up** (`autopilot.scenarios.warmup`): before the take the same selection is made and cleared,
  unrecorded, so the take's selection, toolbar and magnifier are not the first ones in the process.

`[🐶](tg://emoji?name=dog)` links become custom emoji from the profile's `customEmoji` (webp files in `emoji/`): the
markdown converter leaves them as links.

## Where Android differs from the iOS clip

- **Two long presses instead of one.** Android selects text only inside a selected message (a tap opens the message
  menu, which has no text selection); so the first long press selects the message ("1 Selected", the message tinted,
  Reply · Forward below), the second one the word. Quote ends the message selection. iOS opens a context menu with
  the selection inside it.
- **The menu** is Android's floating text toolbar (Copy · Quote · Select all) above the selection, not the iOS menu.
- **The reply panel pushes the chat up** by its height while it is shown (the app's layout), iOS lays it over.
- **The rich-message rendering** is Android's: the nested quote ("> >") renders as one quote block, the code block has
  no language label and no highlighting, the custom emoji are static webp (the iOS clip's files).
- **Theme**: Android's built-in **Night** theme (the closest to the iOS dark appearance), Liquid Glass on as in the
  QR clip; the outgoing bubble is Night's blue, iOS's is purple.
- **The highlight**: the app tints the whole message for a moment and then draws the quote box, which shrinks from the
  cell to the text; iOS highlights the phrase.

## Change the article

Edit `article.md` and record again; no rebuild. It is ordinary markdown: headings, lists, task lists (`- [x]`),
tables, formulas (`$$…$$`), quotes (`>`), code blocks, links. `quote.quote` in `profile.json` is the phrase that gets
selected and quoted, now the table cell "Launch day 🎉"; it must appear exactly once in the article. The finger
holds its first word (`quote.start`), the end handle is dragged just past its last character (`quote.end`). The chat
opens with that phrase at `quoteLine`, so the article needs enough text above and below it to fill the screen (and
below it, enough to keep the sent reply under the crop line at the loop point). `quote.reply` is what rolls in and is
sent; a longer reply needs the Send tap later or a shorter `staggerMs`. The beats are `autopilot.scenarios.quote`
(ms of the clip; `clipMs` is the loop's length, `launchHoldMs` when the message selection appears).

## Another language

1. Copy `article.md` to `article.<lang>.md` and translate it; copy `profile.json` to `profile.<lang>.json`, point
   the article message's `markdownPath` at it and translate `quote.quote` (as it appears in the translated article)
   and `quote.reply`.
2. Set `"appLanguage": "<code>"` for one of the app's built-in languages, or `"languageFile": "<pack>.xml"` (a
   Telegram language pack XML in this folder): every UI string of the clip ("Message", "last seen recently",
   "1 Selected", Copy, Quote, "Reply to quote by …") is the app's own localization.
3. `python3 Tools/promo-demo/quote/record.py --profile Tools/promo-demo/quote/profile.<lang>.json`
   → `clips/quote-replies.<lang>.mp4` and `clips/quote-replies.<lang>-1280x1900.mp4`.

## Checks (every take)

- Real 60 fps: the raw take's capture timestamps and, after the 5× speed-up, every 60 fps slot filled by a distinct
  captured frame during motion (`capture_check.py`, shared with the other clips; the container's declared rate is
  not trusted). No frame is interpolated. Each slot takes the captured frame nearest its time; only inside a motion
  may a stalled (repeated) capture be replaced by the next distinct frame, within one slot: at the start of a motion
  (Send) a later frame would show the change early and hold right after it (the first take of this clip had one such
  hold at Send). The delivered clips must have 0 holds in motion by the luma test (a frame whose mean luma difference
  ×1000 is below 20 between frames that change by more than 100). A frame equal to the previous one amid motion is looked up in the raw take:
  a capture gap fails the take; where the raw capture kept running and the picture did not change, the app held
  still (it is reported, not a failure).
- The loop: the last frame against the first on the lossless stream (the app back in its first state), then the
  delivered last frame encoded as the first frame's picture (bit-identical); the article's frame on screen logged at
  the take's start and after the closing navigation (`geometry t0` / `geometry end`), which must be equal.
- The beats: every touch ran on schedule and found its point; the reply header's tap starts the chat's scroll
  within 0.1 s of its time in the clip.

## Last run (2026-10-28 22:57, take 6 re-encoded: no quick-reactions bubble, speed-up fix)

Raw take 2975 frames (5× slow motion, max gap during motion 47 ms); sped up: 672 frames, 60.0 distinct fps during
motion, 0 repeated frames; delivered full screen and 1280×1900 crop: 60.0 distinct fps, 0 repeated frames, 0 holds in
motion by the luma test (per-frame mean luma difference ×1000 below 20 between frames above 100; around Send: still,
536 as Send fires, then 8810, 8494, … for the flight); app-state seam mean 0.016, max 8, 0 pixels > 8 (full screen);
delivered seam bit-identical (max 0); 6/6 beats on schedule (lag 0 ms), the reply header's scroll −18 ms against its
tap; geometry `article at 0,-430` at both ends; the composer's bottom at y ≈ 1880 of the 1900 crop.

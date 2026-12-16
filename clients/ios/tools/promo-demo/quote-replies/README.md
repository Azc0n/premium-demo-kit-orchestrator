# Quote replies in articles (promo clip)

A screen-only loop of the real app in the offline demo mode (no network, no account): an incoming rich
("article") message, a long press, the selection settles on a phrase, Quote, the reply rolls into the composer,
Send, a tap on the sent reply's header scrolls back to the quoted phrase and highlights it. The last frame is the
first, so the clip loops. Titles ("Quote Replies, Now in Articles", "Hold to select text > Quote") are added in
After Effects, not here.

| File | What it is |
|---|---|
| `clip/quote-replies.mp4` | the deliverable: the whole iPhone 18 Pro screen, 1206×2622, 480 frames at a constant 60 fps (8.0 s), H.264, loops |
| `clip/quote-replies-402x597.mp4` | the same frames cropped to the top 402×597 pt (1206×1792), the part the edit keeps |
| `clip/quote-replies-raw.mp4` | the raw simulator take it was cut from (`simctl recordVideo`, variable frame rate) |
| `profile.json` | the account, the chat with Emma (App Store seed contact) and the clip's choreography (`quoteReplies`) |
| `article.md` | the article Emma sends, in markdown; the app turns it into a rich message itself |
| `record.sh` | the one command: launch, record, cut, check |
| `finish.py` | cuts the loop out of a take, re-times it to 60 fps and checks smoothness and the seam |
| `clip/quote-replies.patch` | every change to the app and the tools, against the 13.1 export: `patch -p1` from the repo root, then `chmod +x tools/promo-demo/quote-replies/record.sh` |

## What the take is made of

The clip is the real app: Emma's article is a rich message made from `article.md` by the app's own markdown
converter, and every step is the real code path (context gesture, menu, text selection, the selection menu's Quote,
the reply panel, the send and its animation, the reply header's navigation and the quote highlight). The autopilot
plays the touches the way a finger does (press feedback, then the control's own action). Six things are demo-only,
all behind `--wallet-demo --demo-quote-script`:

- **The menu keeps the article in place.** For a message taller than the screen the app scrolls its context menu to
  the message's end, above the actions; the held phrase would leave the screen. In the demo the message stays where it
  was held (`TelegramOfflineDemo.contextMenuKeepsTallMessageInPlace`), and the menu's actions sit below the screen.
- **No keyboard.** The composer is never focused (no keyboard, no caret). The reply rolls in one character after
  another, each rising in while it sharpens, like SwiftUI's `.numericText()`: the text is set at once and snippets of
  the field's own rendering are animated over it (`OfflineDemoRollInTextView`).
- **The send is confirmed locally** 0.3 s after Send (clock to check), as the server's answer would.
- **The quote highlight stays 1.2 s** instead of the app's 1.5 s, so the clip fits 8 s.
- **Before the take** the article's menu is opened, a word selected and the menu closed, unrecorded, so the take's
  menu is not the first in the process (the first one costs dropped frames).
- **Only the top 402×597 pt is used** (`quoteReplies.usefulHeight`; the edit cuts the rest, as in the Rich Text
  Editor clip). The chat lays out as if a keyboard filled the screen below that line, so the composer sits on it and
  every beat plays above it; below the line the screen shows whatever is there. Remove `usefulHeight` for a
  full-screen layout.

One fix is in the product itself, not behind the demo flags: dragging a selection's end knob past the end of a line
(a table cell's included) now selects to the line's end (`InstantPageMultiTextAdapter`). Before, a drag to the end
of "Launch day 🎉" stopped inside the emoji, and past a cell's text it jumped to the row's first cell.

Times read 9:41 PM: the article is seeded at 9:41:30 PM today and the reply takes the chat's newest timestamp. Recorded
after 21:41 local time the reply would show the real time; move the article's `time` later in `profile.json` then.
The chat opens exactly where the closing navigation lands (the same scroll to the same quote), so the last frame is
the first; the autopilot logs the article's on-screen frame at both ends (`geometry t0` / `geometry end` in the
`record.sh` output), which must be equal.

## Re-record

```bash
tools/promo-demo/quote-replies/record.sh
```

`record.sh install` first copies the fresh build (`bazel-bin/Telegram/Telegram.ipa`) into the simulator. Record from
a `release_sim_arm64` build (the Make.py build command with `--configuration=release_sim_arm64`), as the delivered
take was: the `-Onone` debug build is slower and dropped frames in earlier takes. The simulator is "iPhone 18 Pro Quote"
(`booted`, iOS 27.0, en_US, 12-hour clock, dark appearance, status bar 9:41);
`DEMO_UDID=<udid>` picks another one. Nothing needs tapping: the app opens Emma's chat and plays the whole
choreography itself (`--demo-quote-script`, `OfflineDemoQuoteAutopilot.swift`), its beats timed by the display's
clock, so every take has the same timing.

`finish.py` cuts the 8 s loop, re-times it to a constant 60 fps (each captured frame used once, within about a frame
of its moment; nothing interpolated) and checks it within the useful area: no dropped frame inside steady 60 Hz
motion, no re-timing repeat, and the seam (the first frame against the picture on screen when the clip starts over).
With `usefulHeight` set it also writes the cropped copy. It exits with 2
otherwise; record again then (a busy Mac can drop simulator frames). It also lists pauses, which are not defects:
simctl writes a frame only when the screen changes, so a held tap or the selection knob, which snaps from
character to character and so changes less often at the slow end of its drag, shows as a longer interval.

## Change the article

Edit `article.md` and record again; no rebuild. It is ordinary markdown, converted by the same code that turns a
typed markdown message into a rich message: headings, lists, task lists (`- [x]`), tables, formulas (`$$…$$`),
nested quotes (`> >`), code blocks with a language (highlighted), links. A custom emoji is
`[🐶](tg://emoji?name=dog)`, where `dog` is a key of `customEmoji` in the profile.

`quoteReplies.quote` in `profile.json` is the phrase that gets selected and quoted, now the table cell
"Launch day 🎉". It must appear exactly once in the article (in a paragraph, a list item or a table cell): the
finger holds its first word, and the end knob is dragged just past its last character. The chat opens with that
phrase in the middle of the screen, so the article needs enough text above and below it to fill the screen (as now:
"Why it matters" sits above the table for that reason).
`quoteReplies.reply` is the reply that is typed and sent. `quoteReplies.timeline` holds every beat in seconds from
the clip's first frame (see `OfflineDemoQuoteScript` for what each one is); `record.sh` reads `press` from it to find
the cut, and `DEMO_DURATION` (default 8.0) is the clip length.

## Translate

1. Copy `article.md` to `article.de.md` and translate it.
2. Copy `profile.json` to `profile.de.json`; point the article message's `markdownPath` at `article.de.md`, and
   translate `quoteReplies.quote` (the phrase as it appears in the translated article) and `quoteReplies.reply`.
   A longer reply takes longer to roll in: move `send` later (`stagger` per character) or shorten `stagger`.
3. The app's own words (Quote, Copy, "Message", "last seen recently", …) come from a language pack: pass a
   `Localizable.strings` export of that language (translations.telegram.org, iOS) with `--strings`.
4. Set the simulator's region so that times and dates read as in that language, then record:

```bash
xcrun simctl spawn booted defaults write .GlobalPreferences AppleLocale -string de_DE
```

```bash
tools/promo-demo/quote-replies/record.sh --profile tools/promo-demo/quote-replies/profile.de.json --strings de.strings --language de --out tools/promo-demo/quote-replies/clip/quote-replies-de.mp4
```

(The region takes effect after the simulator reboots: `xcrun simctl shutdown <udid>`; `record.sh` boots it again.)

## The delivered take

Recorded from a `release_sim_arm64` build: 480 frames, 0 dropped frames inside steady motion, 0 re-timing repeats,
first frame against the picture when the clip starts over 0.32/255 mean in the useful area (max 59, H.264 noise; the autopilot's
`geometry t0` and `geometry end` lines are identical). The clip is tagged with the take's own colour description
(Display P3 primaries, sRGB transfer, BT.709 matrix), so After Effects shows the simulator's colours.

Beats (seconds from the first frame): 0.3 finger down on "Launch" in the table, 0.6 menu opens, 1.45 "Launch"
selected, 1.75–2.25 the end knob drags to the end of the cell ("Launch day 🎉"), 2.6 Quote, ~3.3 the reply panel
with the quote, 3.55–4.65 "Love this part! 🙌" rolls in, 4.95 Send, ~5.4 the reply lands (clock, then check), 5.9
tap on its header, ~6.4 back at the cell, highlighted until ~7.4, then still to 8.0.

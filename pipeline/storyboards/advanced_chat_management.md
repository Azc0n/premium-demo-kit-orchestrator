# advanced_chat_management — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/advanced_chat_management.mp4`, `premium_promo_videos/android/advanced_chat_management.mp4`. All frame numbers are SOURCE frame indices at 60 fps (frame N = N/60 s). Motion onsets come from motion.csv (line k = frame k vs frame k-1).

## 1. Summary

The clip shows Premium "Advanced Chat Management" on the main chat list, in two moves. (1) Three chats (Pizza, Mr.Sticky, Shopping Assistant) lift off the list one after another as floating cards with a shadow, shrink, and fly up into the "Archived Chats" row. The rows below slide up to close the gap, and the archive row's subtitle changes to list the new chats first. This is the Premium "archive new chats / archive & folder management" idea. (2) The "All Chats" folder tab is picked up as an enlarged floating pill and dragged one slot to the right. "Family" moves into the first slot and becomes the selected, default tab, and the list pages over to the Family folder. Premium users can reorder folders and put "All Chats" somewhere other than first. The viewer should notice that archiving is quick and in bulk, that the archive preview updates, and that "All Chats" is no longer forced to be the first tab. A final page-slide resets the screen to the opening state so the clip loops. There is no tap indicator, finger or ring anywhere in either clip. The motions are hand-animated (After Effects-style), not real app gestures.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1170 × 1754 (3x, 390 pt wide → 584.67 pt tall) |
| duration | 4.75 s |
| frame count | 285 (0–284) |
| fps | 60 |
| region | TOP of screen (status bar → nav bar "Chats" → search field → folder tabs → chat list, cut mid-row at the bottom) — placement fact CONFIRMED |
| status bar | visible: "9:41" left, cellular 4 bars, Wi-Fi, full battery (black glyphs) |
| theme | light (default iOS "Day" theme, light-grey nav/header #F7F7F7-ish, white list) |
| seam (first vs last) | 0.749 |
| loop clean | near-clean but NOT under the 0.5 threshold: no content difference, only sub-pixel/encoding differences on avatar edges and text |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1072 (2x, 360 dp wide → 536 dp tall) |
| duration | 4.75 s |
| frame count | 285 (0–284) |
| fps | 60 |
| region | TOP of screen (status-bar area → action bar "Telegram" → folder tabs → chat list, cut mid-row) — placement fact CONFIRMED |
| status bar | area present (~48 px / 24 dp of solid action-bar blue) but EMPTY: no time, no icons. The remake needs a standard status bar added. |
| theme | light, old default blue action bar (measured #517DA3 header, white list). The rightmost 1–2 px column of the source is a dark/grey edge (crop artifact in the original); ignore it in the remake |
| seam | 0.342 |
| loop clean | yes (≤0.5) |

## 3. Timeline

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 30 | 31 f / 0.52 s | Static hold on All Chats list (start state). Charlie's avatar at the very bottom edge (cut off) shows a tiny residual animation (motion ≤0.01) | no | Charlie animated avatar (barely visible) |
| 2 | 31 | 0.517 | 88 | 58 f / 0.97 s | Bulk archive: Pizza row lifts first (f31→, white card with drop shadow, slight scale), rises and shrinks toward the Archived Chats row (f42–48 overlaps archive row). Mr.Sticky lifts as a second card around f40–48 and follows. Shopping Assistant lifts around f54 and follows (≈10–12 f stagger). Cards shrink to small size inside the archive row and disappear behind it (f60–66). Mom, Charlie, Martin Fleming, James Pond, Canard McDuck slide up to fill the gap. The archive subtitle text scrambles/cross-fades (f66–72) from "Duck Tales, Bird News, Blackwing, Rubber Duckman, Platypus" to "Pizza, Mr.Sticky, Shopping Assistant, Duck Tales, Bird News". Ease-out settle f72–88 (peak motion f53–57) | no | 3 chat rows (lift, shadow, scale-down, translate up), rows below (translate up), archive subtitle (text morph), list re-layout |
| 3 | 89 | 1.483 | 109 | 21 f / 0.35 s | Static hold: All Chats with the updated archive row | no | — |
| 4 | 110 | 1.833 | 152 | 43 f / 0.72 s | Folder reorder: the "All Chats" tab grows into an enlarged white rounded pill with a soft shadow (text ≈1.5x, blue) at f110–120 and is dragged right. "Family" slides left into slot 1 (hidden under the pill at f120, visible as "Fam" at f132). At the same time the chat list pages left: the All Chats page slides out and the Family folder page (Mom, Little Sister, Cousin Mary, Dad, Uncle Scrooge) slides in from the right, fully in by about f132. The pill drops into slot 2 and shrinks back to a normal grey label "All Chats" (f132–150). The blue underline stays at slot 1, now under "Family", which turns blue/selected. Peak f115–117, settle to f152 | no (no finger/ring; the drag is implied) | All Chats tab (scale-up, shadow, translate right, scale-down, colour blue→grey), Family tab (translate left, grey→blue), chat list pager (horizontal slide), selection underline (width adapts to "Family") |
| 5 | 153 | 2.550 | 229 | 77 f / 1.28 s | Static hold on Family folder. Only Little Sister's animated (video) avatar plays: zooms/moves and the eyes change from open to a smiling/winking face (motion ≈0.05–0.14, f154–227, with one spike of 0.33 at f180 from the avatar video; Android has the same spike at f180 but only 0.19) | no | Little Sister animated avatar |
| 6 | 230 | 3.833 | 269 | 40 f / 0.67 s | Reset to start: slot-1 and slot-2 tab labels cross-fade back ("Family"→"All Chats" at slot 1, "All Chats"→"Family" at slot 2; f240 shows mixed glyphs "Al amily" / "F aChats"). The list pages left: the Family page slides out to the left and the ORIGINAL All Chats page (old archive subtitle "Duck Tales, Bird News, Blackwing, Rubber Duckman, Platypus", Pizza/Mr.Sticky/Shopping Assistant back in the list) slides in from the right. Underline stays at slot 1 and narrows to "All Chats". Peak f237–240 | no | tab labels (cross-fade), list pager (horizontal slide), underline width |
| 7 | 270 | 4.500 | 284 | 15 f / 0.25 s | Static hold = start state (loops to frame 0) | no | — |

### Android
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 30 | 31 f / 0.52 s | Static hold on All Chats (start state). Charlie's animated avatar (sunglasses glint/shift) finishes its animation f1–18 (motion ≤0.11) | no | Charlie animated avatar |
| 2 | 31 | 0.517 | 88 | 58 f / 0.97 s | Bulk archive, same choreography as iOS: Pizza card lifts (f31–36) and flies into the Archived Chats row (overlapping it at f48). Mr.Sticky follows (f48–60), then Shopping Assistant (f60–66). The cards shrink into the archive row. The rows below slide up. The archive subtitle morphs (f66–72) from "Duck Tales, Bird News, Blackwing" to "Pizza, Mr. Sticky, Shopping Assistant". Settle f72–88 (peak f51–57) | no | 3 rows (lift, shadow, scale, translate), rows below, archive subtitle |
| 3 | 89 | 1.483 | 110 | 22 f / 0.37 s | Static hold | no | — |
| 4 | 111 | 1.850 | 152 | 42 f / 0.70 s | Folder reorder: the "All Chats" tab becomes an enlarged pill (a slightly lighter/darker blue rounded rectangle on the blue action bar, white text ≈1.5x) and moves right to slot 2. "Family" slides into slot 1. The list pages left to the Family folder (Mom, Little Sister, Cousin Mary, Dad, Uncle Scrooge). The pill shrinks back (f138–150, pill background fades). The white underline stays at slot 1 under "Family". Peak f117–118 | no | All Chats tab pill, Family tab, list pager, underline width |
| 5 | 153 | 2.550 | 230 | 78 f / 1.30 s | Static hold on Family. Little Sister's animated avatar plays (f154–229) | no | Little Sister avatar |
| 6 | 231 | 3.850 | 270 | 40 f / 0.67 s | Reset: tab labels cross-fade back, Family page slides out left, original All Chats page slides in from the right. Peak f238–240 | no | tab labels, list pager, underline |
| 7 | 271 | 4.517 | 284 | 14 f / 0.23 s | Static hold = start state | no | — |

Android beats 4 and 6 start 1 frame later than iOS (111/231 vs 110/230). Everything else matches frame for frame.

## 4. Screens & UI

Screens in order, on both platforms: Chat list "All Chats" (start) → same list with archive updated → Chat list "Family" folder → Chat list "All Chats" (start state again). There are no menus, sheets, keyboards or context menus.

### iOS UI elements
Status bar. Nav bar: "Edit" (left, blue), "Chats" (title), compose icon (right, square with pencil, blue). Search field: magnifier and placeholder. Folder tab strip with a blue underline under the selected tab. Pinned-style "Archived Chats" row with a blue gradient circle and a white archive-box icon, on a light-grey background with a 2-line subtitle. Chat rows: 60 pt avatar, bold name, grey time on the right, 1–2 line grey preview, green online dot, blue Premium star after the name, green double check for outgoing read messages, inline emoji/thumbnail before "Sticker"/"Photo".

### Android UI elements
Blank status-bar area (blue). Action bar: hamburger menu icon, "Telegram" title, search icon (white on blue). Folder tabs (white text, selected = white with a white rounded underline; unselected = semi-transparent white). Archived Chats row: blue circle with a white archive icon (down arrow), single-line subtitle. Chat rows: avatar, name, time, preview. Media-type words ("Sticker", "Photo") are in blue accent colour. Green unread counter badge "1" on Mom. Green online dots, blue Premium star, green double checks.

### Strings
| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome (status bar) | status bar | iOS |
| Edit | ui | nav bar left | iOS |
| Chats | ui | nav bar title | iOS |
| Search for messages or users | ui | search field placeholder | iOS |
| Telegram | ui | action bar title | Android |
| All Chats | ui | folder tab 1 (start/end), tab 2 (mid) | both |
| Family | content (user folder name) | folder tab 2 → tab 1 | both |
| Work | content (folder name) | tab 3 | both |
| Games | content (folder name) | tab 4 | both |
| News | content (folder name) | tab 5 | iOS only (Android shows 4 tabs, a 5th not visible) |
| Archived Chats | ui | archive row title | both |
| Duck Tales, Bird News, Blackwing, Rubber Duckman, Platypus | content (archived chat names, joined by the app) | archive subtitle, start/end (2 lines) | iOS |
| Duck Tales, Bird News, Blackwing | content | archive subtitle, start/end (1 line) | Android |
| Pizza, Mr.Sticky, Shopping Assistant, Duck Tales, Bird News | content | archive subtitle after archiving | iOS |
| Pizza, Mr. Sticky, Shopping Assistant | content (note "Mr. Sticky" WITH a space here) | archive subtitle after archiving | Android |
| Pizza | content (name) | row | both |
| Your order is nearby! 🍕 | content (message) | Pizza preview | both |
| 19:45 | content (time) | Pizza | both |
| Mr.Sticky | content (name, no space) | row | both |
| 😄 Sticker | emoji = content (sticker's emoji); "Sticker" = ui | Mr.Sticky preview | iOS (😄) |
| 😅 Sticker | as above | Mr.Sticky preview | Android (😅, "Sticker" in blue) |
| 19:30 | content | Mr.Sticky | both |
| Shopping Assistant | content | row | both |
| Alright, see you at the Mall. | content | preview | both |
| 15:30 | content | Shopping Assistant time | both |
| Mom | content | row (All Chats and Family) | both |
| Don’t forget your lunchbox 😋 | content (typographic apostrophe ’) | Mom preview | both |
| 15:30 | content | Mom time | both |
| 1 | content (unread counter) | Mom badge | Android only |
| Charlie | content | row, + blue Premium star | both |
| Nah, I know a better place. | content | Charlie preview | both |
| 12:30 | content (+ green double check) | Charlie | both |
| Martin Fleming | content | row | both |
| How many shrimps do you have to eat? | content (wraps to 2 lines: "…have to / eat?") | Martin Fleming preview | iOS |
| I swear I did’t pet another cat | content (sic: "did’t", typo in original) | Martin Fleming preview | Android |
| 10:00 | content | Martin Fleming | both |
| James Pond | content | row | both |
| [photo thumb] Photo | thumb = content; "Photo" = ui | James Pond preview | both (Android "Photo" blue) |
| 09:45 | content (+ double check) | James Pond | both |
| Canard McDuck | content | row (bottom, partly visible) | both |
| Lightning fast, just like Telegram! | content | Canard McDuck preview | Android (visible); iOS row cut before the preview |
| 09:20 | content | Canard McDuck | both |
| Donald | content | next row, only top of name visible | Android (time partially visible, unreadable/likely 09:20; preview not visible) |
| Little Sister | content | Family folder row, + Premium star | both |
| Yay, you are awesome! | content | Little Sister preview | both |
| 15:15 | content | Little Sister | both |
| Cousin Mary | content | Family row | both |
| [raccoon thumb] I saw a racoon yesterday | content (sic "racoon") | Cousin Mary preview | iOS |
| [raccoon thumb] I saw a racoon yesterday 😧 | content (trailing worried/anguished face; exact codepoint 😧 vs 😦 not certain) | Cousin Mary preview | Android |
| 09:45 | content (+ double check) | Cousin Mary | both |
| Dad | content | Family row | both |
| 🤔 Sticker | emoji content + ui "Sticker" | Dad preview | both |
| 09:20 | content | Dad | both |
| Uncle Scrooge | content | Family row | both |
| Have you seen my lucky coin? | content | Uncle Scrooge preview | both |
| 07:00 | content | Uncle Scrooge | both |

Original artifact (iOS only): the whole Pizza row (avatar, name, preview, time) is drawn about 10 px (≈3.3 pt) further left than the other rows in every frame where it is at rest, including f0 and f270–284 (avatar x≈20 vs 30, name x≈232 vs 242, time right edge ≈1130 vs 1140). It is a leftover of the AE card layer. The remake must align Pizza with the other rows.

Online dots seen on the frames: Pizza, Charlie, James Pond and Cousin Mary on both platforms; Little Sister on Android only; Mom only in the Family folder (both platforms), not in All Chats.

The "Duck Tales", "Bird News", "Blackwing", "Rubber Duckman" and "Platypus" chats are never shown as rows. They exist only as names in the archive subtitle.

## 5. Assets

All avatars are custom content: the Telegram "duck" mascot illustration series (the same set as other Premium promo clips). None ship with the app.

| asset | type | description | animated? | where | platform |
|---|---|---|---|---|---|
| Pizza | avatar | duck in a red/yellow cap with a pizza box, green background | no | All Chats | both |
| Mr.Sticky | avatar | duck carrying a brown bag covered in sticker emojis, blue background | no | All Chats | both |
| Shopping Assistant | avatar | duck in a blue cap with a phone, bank card and shopping bag, orange background | no | All Chats | both |
| Mom | avatar | duck under a blue umbrella, purple background | no | All Chats + Family | both |
| Charlie | avatar | duck with black sunglasses, cyan background | YES (animated profile video; plays f0–18) | All Chats (bottom) | both |
| Martin Fleming | avatar | pink flamingo-duck with a camera and flowers, pink background | no | All Chats | both |
| James Pond | avatar | purple devil-duck, magenta background | no | All Chats | both |
| Canard McDuck | avatar | duck in a red racing helmet and goggles with a "1" medal, red background | no | All Chats | both |
| Donald | avatar | yellow/orange, only the top edge visible | unknown | All Chats bottom | Android |
| Little Sister | avatar | duck in a Hello-Kitty-style white cat hood with a pink bow, pink background | YES (video avatar; zooms and eyes turn smiling, f155–229) | Family | both |
| Cousin Mary | avatar | duck with a gamer headset and cat-ear hood at a keyboard, blue background | no | Family | both |
| Dad | avatar | duck with glasses holding lab flasks, yellow background | no | Family | both |
| Uncle Scrooge | avatar | duck in a top hat with dollar-sign eyes and banknotes, green background | no | Family | both |
| Raccoon thumbnail | photo (media thumbnail) | tiny photo/sticker of a raccoon, in Cousin Mary's preview | no | Family | both |
| Duck photo thumbnail | photo | small yellow duck with a heart on a blue background, in James Pond's preview | no | All Chats | both |
| Archive icon | icon (Telegram bundled) | blue circle with an archive box (iOS) / box with a down arrow (Android) | no | archive row | both |
| Premium star | icon (bundled) | blue star badge after a name | no | Charlie, Little Sister | both |
| Double check | icon (bundled) | green read checks | no | Charlie, James Pond, Cousin Mary | both |
| Emoji 🍕 😄/😅 😋 🤔 😧 | emoji (system/Telegram emoji font) | in previews | no | previews | both |
| Background | wallpaper | none (chat list only) | — | — | — |

The sticker messages (Mr.Sticky, Dad) only need the sticker's emoji for the preview. The actual sticker files are not visible.

## 6. Loop

- The seam values are iOS 0.749 and Android 0.342. Both have identical content at the start and the end. iOS is slightly over the 0.5 threshold from sub-pixel/encoding drift (faint avatar and text outlines in the diff). Android is clean.
- The end state equals the start state: All Chats selected at slot 1, the original tab order, and the archive with its original subtitle containing Pizza, Mr.Sticky and Shopping Assistant. The original resets with a "cheat" page-slide (f230–269), not by un-archiving.
- For the remake: (a) Seed so the start state can be restored exactly. After the clip, unarchive the 3 chats and restore the folder order in-app, or capture the start state first and cut back to it. Better: (b) script a real return path. The cleanest in-app option is to do the reset with the same cross-fade/page-slide trick, as a demo-mode-only transition that reloads the initial dialog list and folder order. (c) Animated avatars (Charlie, Little Sister) must be in the same playback phase at f284 and f0. Freeze them or make their loop length divide the clip length (285 f). Otherwise use static avatars. (d) Keep the 15-frame static hold at the end and the 31-frame hold at the start, so the seam falls inside a static stretch.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| top chrome | status bar 9:41, "Edit" / "Chats" / compose, search field | no status bar content, hamburger / "Telegram" / search; no visible search field |
| tabs | 5 visible: All Chats, Family, Work, Games, News | 4 visible: All Chats, Family, Work, Games |
| archive subtitle (start) | Duck Tales, Bird News, Blackwing, Rubber Duckman, Platypus (2 lines) | Duck Tales, Bird News, Blackwing (1 line) |
| archive subtitle (after) | Pizza, Mr.Sticky, Shopping Assistant, Duck Tales, Bird News | Pizza, Mr. Sticky, Shopping Assistant |
| Mr.Sticky emoji | 😄 | 😅 |
| Mom unread badge | none | green "1" |
| Martin Fleming text | How many shrimps do you have to eat? | I swear I did’t pet another cat |
| Cousin Mary text | I saw a racoon yesterday | I saw a racoon yesterday 😧 |
| media words | grey | blue accent |
| online dots | Little Sister has none | Little Sister has one |
| tab pill | white pill, blue text | blue pill on blue bar, white text |
| list rows visible | start: archive + 4 full rows (Pizza…Mom) + top of Charlie; after archiving: archive + 4 full rows (Mom…James Pond) + top of Canard McDuck | start: archive + 5 full rows (Pizza…Charlie) + top of Martin Fleming; after archiving: archive + 6 full rows (Mom…Canard McDuck) + top of Donald (denser) |
| timing | beats at 31 / 110 / 230 | beats at 31 / 111 / 231 (1 frame later for timeline rows 4 and 6, the folder move and the reset; the archive beat starts at f31 on both) |
| length | 285 f | 285 f |

## 8. Old-design elements

- iOS: the opaque light-grey flat nav bar with "Edit" and compose icon, the separate rounded grey search field, and the text-only folder tabs with a blue underline. Current iOS Telegram (iOS 26 "glass" design) uses a glass/translucent large-title header, a different search bar and a floating glass tab bar at the bottom (not visible here since the clip is top-only). The folder strip style (capsule or underline) in the current build is UNKNOWN until recorded. The archive row style (blue gradient circle) may differ. Fonts are SF Pro (same family; sizes may differ). The status bar glyphs are the older iPhone style.
- Android: the solid blue (#527DA3) action bar with "Telegram" title and hamburger is the old default theme. Current Android Telegram uses a different header (title may read "Telegram" or the account, with lighter/blue-tinted theme variants), Material folder tabs with a rounded indicator, the newer archive icon, and different row metrics. The status bar is missing entirely and must be added (time, Wi-Fi, battery).
- Both: the Premium star badge, avatar sizes, unread badge colour (green) and online dot may have changed in current builds (UNKNOWN). The hand-made "lift cards and fly into archive" and "tab pill" animations are not app animations. The real apps archive via swipe or multi-select + "Archive" (with the archive row bouncing) and reorder folders via long-press on the tab → "Reorder" and drag (Premium allows moving All Chats). The look of the real reorder mode in the current builds is UNKNOWN.

## 9. Demo-mode requirements

- Account: Telegram Premium active (needed to move "All Chats" from first position and for the Premium stars on contacts). Premium status shown on Charlie and Little Sister (blue star = Premium badge).
- Contacts/chats (offline seeded, with avatars): Pizza, Mr.Sticky, Shopping Assistant, Mom, Charlie (animated avatar), Martin Fleming, James Pond, Canard McDuck, Donald, Little Sister (animated avatar), Cousin Mary, Dad, Uncle Scrooge. Archived chats: Duck Tales, Bird News, Blackwing, Rubber Duckman, Platypus (names only; avatars not shown).
- Last messages with times, read states (outgoing double check on Charlie, James Pond, Cousin Mary), media (photo thumbnail for James Pond and Cousin Mary; sticker with emoji 😄/😅 for Mr.Sticky and 🤔 for Dad), unread count 1 on Mom (Android), online status (Pizza, Charlie, James Pond, Cousin Mary; Little Sister on Android; Mom online only inside Family in the original, an inconsistency to decide).
- Folders: All Chats, Family (Mom, Little Sister, Cousin Mary, Dad, Uncle Scrooge, in this order), Work, Games, News (contents of Work/Games/News are never shown). Folder tabs shown at the top (not the iOS sidebar).
- Must work offline: chat list rendering, archiving (moving 3 dialogs into the archive and updating the archive preview), folder reordering incl. All Chats, folder switching, and the reset to the start state.
- Scripted interactions with timing, and taps that must now be VISIBLE as tap indicators per the remake requirements:
  1. f0–30 hold.
  2. f31–88 archive the 3 chats. Option A: long-press Pizza (enters selection), tap Mr.Sticky, tap Shopping Assistant, tap "Archive", which adds about 1–1.5 s. Option B: a scripted demo animation matching the original. The scenario timing must be redesigned around the real gesture.
  3. f89–109 hold.
  4. f110–152 long-press on the "All Chats" tab → drag to slot 2 (or the real "Reorder" mode, then a drag, then done). Family becomes first/selected and the list switches to Family.
  5. f153–229 hold on Family.
  6. f230–269 return to start (scripted reset).
  7. f270–284 hold.
- Server-config gates: Premium features enabled, folder tabs enabled (dialog filters), archive enabled.

## 10. Localization

- UI strings (language pack): "Edit", "Chats", "Search for messages or users" (iOS), "Telegram" (Android title), "All Chats", "Archived Chats", "Sticker", "Photo". The status-bar time "9:41" is not translated, but the time format may follow locale.
- Content strings (need a translation per language): folder names Family, Work, Games, News. Chat names Pizza, Mr.Sticky, Shopping Assistant, Mom, Charlie, Martin Fleming, James Pond, Canard McDuck, Donald, Little Sister, Cousin Mary, Dad, Uncle Scrooge, Duck Tales, Bird News, Blackwing, Rubber Duckman, Platypus. Messages "Your order is nearby! 🍕", "Alright, see you at the Mall.", "Don’t forget your lunchbox 😋", "Nah, I know a better place.", "How many shrimps do you have to eat?" (iOS) / "I swear I did’t pet another cat" (Android; fix the typo → "didn’t"), "Yay, you are awesome!", "I saw a racoon yesterday" (sic, consider "raccoon"), "Have you seen my lucky coin?", "Lightning fast, just like Telegram!". Times 19:45, 19:30, 15:30, 15:15, 12:30, 10:00, 09:45, 09:20, 07:00 (24h; some locales may want 12h).
- Length risks: long folder names (e.g. German "Familie", "Arbeit", "Spiele", "Nachrichten") change tab widths and how many tabs fit. The pill drag distance depends on the "All Chats"/"Family" widths. The archive subtitle wraps differently: it is generated by the app from chat names, so the two-line iOS layout can become one or three lines. Long previews ("How many shrimps…") wrap and change row height. "All Chats" is long in some languages (e.g. "Alle Chats", "Все чаты", "Tutte le chat"). The timing of beat 4 should not depend on text width.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

**Checked**
- ffprobe: iOS h264 1170×1754, 60/1, 285 frames; Android h264 720×1072, 60/1, 285 frames. Matches §2.
- seam.txt: iOS 0.749464, Android 0.341958. Matches §2 and §6.
- Motion onsets (value >0.3 after ≥10 quiet frames; csv row k = frame k vs k−1). iOS: f32 (rise from f31), f110, f180, f230. Android: f33 (rise from f31), f111, f231. All main onsets fall within ±6 f of timeline rows 2, 4 and 6. The iOS f180 onset (0.33, a single spike) is the Little Sister video avatar inside row 5. It is not a new beat, and it is now noted in row 5. Every timeline row with motion has motion in the csv. Hold rows 3 and 7 are at or below 0.06. Android row 1 shows the Charlie avatar motion (≤0.11, f1–17), as stated. iOS row 1 stays ≤0.02.
- Strings: compared verbatim on iOS f0, f96, f120, f132, f168, f240, f276 and Android f0, f96, f120, f144, f168, f240, f276. All names, previews, times, tab labels, archive subtitles, the "Mr. Sticky" spacing difference, "did’t" and "racoon" (sic), the ’ apostrophes, the 😄 (iOS) and 😅 (Android) Mr.Sticky emoji and the 😧 on Android Cousin Mary are correct. Donald's time is cut off but reads as 09:20.
- Region/status bar/theme: both clips are top-of-screen and light theme. iOS has the full status bar (9:41, 4 bars, Wi-Fi, battery). Android's 0–60 px status-bar area is solid blue with no content. Confirmed.
- iOS vs Android: verified on the frames. The tab pill is white with blue text on iOS and lighter blue with white text on Android. Android shows 4 tabs (no News) and the Mom badge "1". Little Sister has an online dot only on Android. Media words are blue on Android. Archive subtitles are 1 line vs 2. Beats 4 and 6 start 1 f later on Android.
- Assets: all avatars, the two thumbnails, the archive icons, the Premium star, double checks, online dots and emoji listed in §5 are present. No wallpaper, stickers or other media appear. No missing asset found.

**Wrong → corrected**
1. §7 "1 frame later for beats 2 and 3": the 1-frame offset applies to timeline rows 4 and 6 (folder move and reset). The archive beat starts at f31 on both. The structured summary's "Android's beats 2 and 3" wording has the same error.
2. §7 "list rows visible" (archive + ~5 / ~6 rows) was too vague and wrong for iOS. At the start iOS shows only 4 full rows plus the top of Charlie. Replaced with exact counts for the start and after-archiving states on each platform.
3. Row 5 (iOS): the Little Sister motion range is now f154–227, and the f180 spike (0.33 iOS / 0.19 Android) is noted.
4. Added a note on an original artifact the storyboard missed: on iOS the Pizza row is offset about 10 px to the left of the other rows, including in the loop frames.
5. Added a consolidated list of online dots, including Mom's dot, which appears only in the Family folder.
6. Android theme: measured header colour #517DA3, plus a note about the dark 1–2 px right-edge column.

Everything else in §1–§10 was confirmed as written.

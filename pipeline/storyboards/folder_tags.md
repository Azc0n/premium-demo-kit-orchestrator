# folder_tags — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/folder_tags.mp4`, `premium_promo_videos/android/folder_tags.mp4`.
All frame numbers are SOURCE frame indices at 60 fps. Onsets were taken from motion.csv and from per-frame colour measurements of each tab label, the nav/header background, a chat name and two tag pills (script: scratchpad/scripts/ft_regions.py, outputs ios_ft.txt / and_ft.txt).

## 1. Summary

The clip demonstrates **Folder Tags** (Premium): in the chat list every chat row shows small coloured pills with the names of the chat folders it belongs to (DELIVERY, CLAIM, ORDERS, VIP, FEEDBACK, "+3" overflow). The clip has no navigation and no taps. It is a single static chat-list screen, with a post-production style "spotlight" animation on top. The whole screen fades to about 30 % (chrome, avatars, names, message previews, times, checks and badges). Only the folder-tab labels and the coloured tag pills stay at full strength. Then the folders are highlighted one after another, Orders → Delivery → VIP → Feedback. Each one's tab label grows (about 1.15–1.17×) and turns that folder's colour, and every matching tag pill in the list grows slightly (about 1.05×). On Android the blue header background also tints to a pale version of that colour. After Feedback the dim fades out and the normal list holds until the loop. The viewer is meant to notice that each folder has a colour and that the colour links the folder tab to the tags on the chats.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 3.500 s |
| frame count | 210 (0–209) |
| fps | 60 |
| region | TOP of the screen. Status bar, nav bar ("Edit / Chats 🍰 / compose"), folder tab strip, then about 5.75 chat rows (rows start at y≈270 and are ≈139 px tall; Jessica's row shows only its top ≈105 px, avatar cut at the bottom). This matches the paywall placement fact. |
| status bar | visible: "9:41" at left; cellular (4 bars), Wi-Fi and full battery at right, black glyphs, no carrier text. The Dynamic Island/notch is not visible. The status bar is never dimmed. |
| theme | light (day, default blue accent) |
| seam (first vs last) | 0.0226 |
| loop clean | yes |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 3.500 s |
| frame count | 210 (0–209) |
| fps | 60 |
| region | TOP of the screen. A blue header runs from y=0 (status-bar area plus action bar with ≡, "Telegram 🍰" and search), then the folder tab strip (ends at y≈242), then 6 chat rows. All six are almost complete: Jessica's avatar, name and preview are fully visible and only the last ≈6 px of her row (and its bottom divider) are cut. This matches the placement fact. |
| status bar | NOT visible as content. The top ~60 px is plain header blue (#517DA3-ish) with no time and no icons. The user's new spec requires a standard status bar for top clips, so the remake must add one. |
| theme | light (default blue theme, old "Telegram" blue action bar) |
| seam (first vs last) | 0.0714 |
| loop clean | yes |

## 3. Timeline

Easing: every transition is smooth (ease-in-out). Highlight grow phases take 12–13 frames, holds 2–3 frames, shrink phases 13 frames. Each folder occupies exactly a 30-frame (0.5 s) slot.

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 1 | 2 f (0.03 s) | Normal chat list, static (start state). | no | nothing |
| 2 | 2 | 0.033 | 29 | 28 f (0.47 s) | **Dim in**: everything except the status bar, the inactive folder-tab labels and the tag pills fades to about 30 % (whitened). Dims: "Edit", "Chats" + 🍰, compose icon, "All Chats" label and its blue underline, avatars, names, previews, times, read checks, unread badges. | no | opacity of nav items, All Chats tab + underline, every row's avatar/text/badge/check |
| 3 | 30 | 0.500 | 31 | 2 f | Dimmed hold. | no | nothing |
| 4 | 32 | 0.533 | 44 | 13 f | **Orders** tab label grows (≈1.17×, 82→96 px wide), colour grey → red (#E53935-ish). ORDERS pills (Sister, Alicia) grow ≈1.05×. | no | "Orders" tab label (scale + colour), ORDERS pills (scale) |
| 5 | 44 | 0.733 | 46 | 3 f | Orders peak hold. | no | nothing |
| 6 | 47 | 0.783 | 59 | 13 f | Orders label and pills shrink back to the normal grey label and normal pill size. | no | same as #4, reversed |
| 7 | 60 | 1.000 | 61 | 2 f | Dimmed hold. | no | nothing |
| 8 | 62 | 1.033 | 74 | 13 f | **Delivery** label grows and turns green. DELIVERY pills (Peter Parker, Alicia) grow. | no | "Delivery" label, DELIVERY pills |
| 9 | 74 | 1.233 | 76 | 3 f | Delivery peak hold. | no | nothing |
| 10 | 77 | 1.283 | 89 | 13 f | Delivery shrinks back. | no | same, reversed |
| 11 | 90 | 1.500 | 91 | 2 f | Dimmed hold. | no | nothing |
| 12 | 92 | 1.533 | 104 | 13 f | **VIP** label grows and turns blue. VIP pills (Sister, Alicia, Patrick) grow. | no | "VIP" label, VIP pills |
| 13 | 104 | 1.733 | 106 | 3 f | VIP peak hold. | no | nothing |
| 14 | 107 | 1.783 | 119 | 13 f | VIP shrinks back. | no | same, reversed |
| 15 | 120 | 2.000 | 121 | 2 f | Dimmed hold. | no | nothing |
| 16 | 122 | 2.033 | 134 | 13 f | **Feedback** label grows and turns purple. FEEDBACK pills (Rob, Patrick) grow. | no | "Feedback" label, FEEDBACK pills |
| 17 | 134 | 2.233 | 136 | 3 f | Feedback peak hold. | no | nothing |
| 18 | 137 | 2.283 | 149 | 13 f | Feedback shrinks back. | no | same, reversed |
| 19 | 150 | 2.500 | 151 | 2 f | Dimmed hold. | no | nothing |
| 20 | 152 | 2.533 | 179 | 28 f (0.47 s) | **Dim out**: everything returns to full opacity (exact reverse of #2). | no | same elements as #2 |
| 21 | 180 | 3.000 | 209 | 30 f (0.50 s) | Normal chat list, static (end state = start state). | no | nothing |

The CLAIM pill (Peter Parker), the "+3" pill (Alicia) and the "E…" sixth tab are never highlighted.

### Android
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 2 | 3 f | Normal chat list, static. | no | nothing |
| 2 | 3 | 0.050 | 29 | 27 f (0.45 s) | **Dim in**: the header background goes from blue (81,125,163) to pale blue-grey (201,216,227). ≡, "Telegram 🍰", search and the "All Chats" label + white underline fade. Rows (avatars, names, previews, times, checks, green unread badges) fade to about 30 %. The inactive tab labels (white) and the tag pills stay at full strength. | no | header bg colour, header icons/title, All Chats tab + underline, row contents |
| 3 | 30 | 0.500 | 30 | 1 f | Dimmed hold. | no | nothing |
| 4 | 31 | 0.517 | 43 | 13 f | **Orders** label grows (≈1.15×) and turns red-brown (#C94040-ish). Header bg tints to pale pink (≈243,218,217). ORDERS pills (Sister, Alicia) grow. | no | "Orders" label, header bg tint, ORDERS pills |
| 5 | 43 | 0.717 | 46 | 4 f | Orders peak hold. | no | nothing |
| 6 | 47 | 0.783 | 60 | 14 f | Orders returns. Header back to pale blue-grey. | no | reverse of #4 |
| 7 | 61 | 1.017 | 61 | 1 f | Dimmed hold. | no | nothing |
| 8 | 62 | 1.033 | 74 | 13 f | **Delivery** label grows, turns green. Header tints pale green (≈211,232,204). DELIVERY pills (Peter Parker, Alicia) grow. | no | "Delivery" label, header tint, DELIVERY pills |
| 9 | 74 | 1.233 | 76 | 3 f | Delivery peak hold. | no | nothing |
| 10 | 77 | 1.283 | 89 | 13 f | Delivery returns. | no | reverse |
| 11 | 90 | 1.500 | 91 | 2 f | Dimmed hold. | no | nothing |
| 12 | 92 | 1.533 | 104 | 13 f | **VIP** label grows, turns blue. Header tints light sky blue (≈185,212,235). VIP pills (Sister, Alicia, Patrick) grow. | no | "VIP" label, header tint, VIP pills |
| 13 | 104 | 1.733 | 106 | 3 f | VIP peak hold. | no | nothing |
| 14 | 107 | 1.783 | 119 | 13 f | VIP returns. | no | reverse |
| 15 | 120 | 2.000 | 120 | 1 f | Dimmed hold. | no | nothing |
| 16 | 121 | 2.017 | 134 | 14 f | **Feedback** label grows, turns purple. Header tints lavender (≈230,216,244). FEEDBACK pills (Rob, Patrick) grow. | no | "Feedback" label, header tint, FEEDBACK pills |
| 17 | 134 | 2.233 | 136 | 3 f | Feedback peak hold. | no | nothing |
| 18 | 137 | 2.283 | 150 | 14 f | Feedback returns. | no | reverse |
| 19 | 151 | 2.517 | 151 | 1 f | Dimmed hold. | no | nothing |
| 20 | 152 | 2.533 | 179 | 28 f (0.47 s) | **Dim out**: header back to blue, all content back to full opacity. | no | same as #2, reversed |
| 21 | 180 | 3.000 | 209 | 30 f (0.50 s) | Normal chat list, static. | no | nothing |

Note: Android motion.csv alternates between ~0.25 and ~0.02 inside the transitions. Per-frame colour measurements show a change on every frame, so this is encoder noise and not 30 fps duplication.

## 4. Screens & UI

One screen only: **Chats list** (main tab, "All Chats" folder selected), light theme. There are no menus, sheets, keyboards, taps or scrolls.

Element order, top to bottom:
- iOS: status bar → nav bar (left "Edit", centre "Chats" + emoji status 🍰, right compose icon) → folder tab strip (All Chats [selected, blue, with blue underline], Orders, Delivery, VIP, Feedback, a sixth tab cut at the right edge showing only "E") → hairline → 6 chat rows (the 6th cut off).
- Android: blue header (status-bar area empty) → action bar (≡ drawer icon, "Telegram" + 🍰, search icon) → folder tabs on blue (All Chats [selected, white underline], Orders, Delivery, VIP, Feedback, all white text) → 6 chat rows (white background, hairline dividers).

Chat row layout, both platforms: round avatar, bold name, time at right with optional double read-check before it, grey one-line preview, a tag-pill line below the preview, and an optional unread counter at right.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome (status bar time) | status bar left | iOS |
| Edit | ui chrome | nav bar left | iOS |
| Chats | ui chrome | nav bar title | iOS |
| 🍰 | user content (emoji status of the account) | after the nav title | iOS, Android |
| Telegram | ui chrome | action bar title | Android |
| All Chats | ui chrome (default "All Chats" folder) | first folder tab, selected | iOS, Android |
| Orders | user content (folder name) | folder tab 2 | iOS, Android |
| Delivery | user content (folder name) | folder tab 3 | iOS, Android |
| VIP | user content (folder name) | folder tab 4 | iOS, Android |
| Feedback | user content (folder name) | folder tab 5 | iOS, Android |
| E… (truncated, only "E" visible) | user content (folder name, unknown, cut at the screen edge) | folder tab 6 | iOS only |
| Peter Parker | content (name) | row 1 | both |
| Delivery will be in 5 minutes. | content (outgoing message, read ✓✓) | row 1 preview | both |
| 9:41 | content (time) | row 1 time | both |
| DELIVERY | folder tag (folder name, uppercased by the app) | row 1 pill 1, green | both |
| CLAIM | folder tag | row 1 pill 2, orange | both |
| Sister | content (name) | row 2 | both |
| Can I order a custom cake? | content (incoming) | row 2 preview | both |
| 9:41 | content | row 2 time | both |
| 2 | content (unread counter) | row 2 badge (iOS blue, Android green) | both |
| ORDERS | folder tag | row 2 pill 1, red | both |
| VIP | folder tag | row 2 pill 2, blue | both |
| Rob | content (name) | row 3 | both |
| Loved the birthday cake design! | content (incoming) | row 3 preview | both |
| 9:41 | content | row 3 time | both |
| 1 | content (unread counter) | row 3 badge | both |
| FEEDBACK | folder tag | row 3 pill, purple | both |
| Alicia | content (name) | row 4 | both |
| Yes, we have gluten-free bread available! | content (outgoing, read ✓✓) | row 4 preview | both |
| 9:41 | content | row 4 time | both |
| ORDERS | folder tag | row 4 pill 1, red | both |
| DELIVERY | folder tag | row 4 pill 2, green | both |
| VIP | folder tag | row 4 pill 3, blue | both |
| +3 | ui (overflow counter pill, grey) | row 4 pill 4 | both |
| Patrick | content (name) | row 5 | both |
| Need more vegan options, please. | content (incoming, read) | row 5 preview | both |
| 9:41 | content | row 5 time | both |
| FEEDBACK | folder tag | row 5 pill 1, purple | both |
| VIP | folder tag | row 5 pill 2, blue | both |
| Jessica | content (name) | row 6 | both |
| Nice, got it. | content (incoming, read) | row 6 preview | both |
| 9:41 | content | row 6 time | both |

Icons: iOS compose (square with pencil), green double check marks; Android ≡ hamburger, search magnifier, green double check marks.

Folder setup implied by the frames: at least 7 user folders. Orders (red), Delivery (green), VIP (blue), Feedback (purple), "E…" (6th tab, colour unknown), Claim (orange, not in the visible tabs, so 7th or later), and at least 1 more, because Alicia has ORDERS/DELIVERY/VIP plus "+3" hidden tags. Which 3 folders hide behind Alicia's "+3" cannot be determined.

## 5. Assets

| type | description | animated? | where | platform | origin |
|---|---|---|---|---|---|
| avatar (photo) | Peter Parker: young man, dark swept hair, stubble, black high-collar jacket, teal/cyan-lit background | no | row 1 | both | custom content |
| avatar (photo) | Sister: person in a white motorcycle helmet holding a phone or visor in front of the face, red top printed "MINIST…", pale grey-blue background | no | row 2 | both | custom |
| avatar (photo) | Rob: young Black man, reflective round sunglasses, black beanie, bright blue hoodie, light grey background | no | row 3 | both | custom |
| avatar (photo) | Alicia: young woman with long auburn/red-brown hair, looking aside, teal/cyan wall background | no | row 4 | both | custom |
| avatar (photo) | Patrick: smiling man in a straw fedora with a black band, biting a rainbow swirl lollipop, navy T-shirt, split yellow/teal background | no | row 5 | both | custom |
| avatar (photo) | Jessica: woman with long dark teal-dyed hair, colourful graffiti background (row cut off) | no | row 6 | both | custom |
| emoji status | 🍰 shortcake slice (strawberry on top, Apple-style emoji art), shown next to the title | no motion visible (static for the whole clip) | nav/action bar title | both | Telegram emoji status. Whether it is a custom-emoji status document or the plain 🍰 cannot be determined |
| icon | compose / new message (square with pencil), blue | no | nav bar right | iOS | Telegram bundled |
| icon | double read checks (green) | no | rows 1 and 4 | both | bundled |
| icon | hamburger ≡, search magnifier (white) | no | action bar | Android | bundled |
| tag pills | coloured rounded rectangles with uppercase folder names (folder colour palette: red, green, blue, purple, orange; grey "+3") | animated only by the demo highlight (scale) | rows | both | app-rendered from folder colours |
| background | plain white list / light nav bar (iOS); blue header (Android). No wallpaper | — | — | both | app theme |

No stickers, animated emoji, photos or videos in messages, gifts or wallpapers.

## 6. Loop

- Seam: iOS 0.0226, Android 0.0714 (both ≤0.5), so both loop perfectly. First and last frames are the identical normal chat list. The visible difference is only encoder noise.
- The scenario is symmetric: dim in → 4 highlights, each returning to the neutral state → dim out → 30-frame normal hold. Across the wrap there are 32 normal frames on iOS (180–209 + 0–1) and 33 on Android (180–209 + 0–2) before the dim starts again.
- Remake rule: the end state must equal the start state. The same list, the same tab selection ("All Chats"), no scroll offset, no unread or online changes, the same clock (9:41 / status bar unchanged), no transient UI (no toasts, typing indicators, connection status "Updating…"/"Connecting…"), and no animated emoji status that would be in a different phase. Because nothing in the app state changes (it is a pure overlay effect), looping only needs the effect to fully return to 0 before frame 180 and every live animation to be disabled or frozen.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| status bar | visible ("9:41", signal, Wi-Fi, battery) | absent (empty header blue) |
| header | light grey nav bar: "Edit" / "Chats" 🍰 / compose | blue action bar: ≡ / "Telegram" 🍰 / search |
| tab strip | grey labels on a light bar, blue selected + blue underline; a sixth tab "E…" peeks at the right | white labels on blue, white underline; only 5 tabs visible (no sixth peek) |
| dim | nav bar background stays light. Status bar not dimmed | header background fades from blue to pale blue-grey |
| highlight | label scale + colour only, no background tint | label scale + colour, and the header background tints to a pale folder colour |
| highlight colours | Orders bright red, Delivery green, VIP blue (#1E88E5-ish), Feedback purple (#A64DD4-ish) | Orders darker red, Delivery green, VIP blue, Feedback purple. Same hues, slightly different tones |
| unread badges | blue | green |
| timing | dim 2–29; slots 32/62/92/122, each 28 f; undim 152–179; hold 180–209 | dim 3–29; slots 31/62/92/121, 28–30 f; undim 152–179; hold 180–209. Within 1 frame of iOS |
| content | identical names, messages, tags, counters, times | identical |
| length | 210 frames | 210 frames |

## 8. Old-design elements

- iOS: the opaque light-grey nav bar with text "Edit" and the compose glyph, the folder tab strip with a thin blue underline indicator under "All Chats", and system-font sizes from iOS 15–17-era Telegram. The current telegram-ios-master (2025–26 redesign) probably differs: glass/blurred nav bar and buttons, and a different folder-tab selection indicator (capsule vs underline). **Verify in the current build; unknown from these frames.** The bottom tab bar is not visible in this region.
- iOS status bar shows no Dynamic Island (older capture device). The new capture (iPhone 18 Pro per the iOS skill) will show a Dynamic Island area.
- Android: the classic blue (#517DA3) action bar titled "Telegram", white tab labels on blue, a white underline indicator, green unread counters (old default theme), and no status bar content. Current tmessages-beta-private may use a different header colour/style, blue counters, and different tab indicator/pill styling. **Verify in the current build.**
- Tag pills: small uppercase semibold text in a tinted rounded rectangle. The current pill shape, case and font size in both apps are unknown and must be checked; the frames show the old style.
- Fonts: SF Pro (iOS) and Roboto (Android) at the old sizes. Row height ≈139 px at 720 px width (iOS) and ≈139 px (Android).
- The highlight/dim effect itself is not an app feature. It is an overlay animation (added in post or by a demo hook) and must be re-implemented.

## 9. Demo-mode requirements

Seed offline:
- Account: Telegram Premium active (folder tags are Premium-only). Emoji status 🍰 set on self, static. Light day theme, default accent.
- Settings: Folders → "Show Folder Tags" ON. Folder tab strip on top (iOS/Android default, not the side tabs). "All Chats" first and selected.
- Folders, in order, with colours: Orders (red), Delivery (green), VIP (blue), Feedback (purple), a 6th folder starting with "E" (iOS shows a peek; its name and colour are unknown, so pick one, e.g. "Events"), Claim (orange), plus at least one more so that Alicia gets "+3" (Alicia must belong to 6 folders: Orders, Delivery, VIP + 3 later ones). Membership: Peter Parker = Delivery + Claim; Sister = Orders + VIP; Rob = Feedback; Alicia = Orders + Delivery + VIP + 3 more; Patrick = Feedback + VIP; Jessica = none.
- Chats (private users with photo avatars, in this order, all last-message time 9:41):
  1. Peter Parker: outgoing "Delivery will be in 5 minutes.", read (✓✓)
  2. Sister: incoming "Can I order a custom cake?", 2 unread
  3. Rob: incoming "Loved the birthday cake design!", 1 unread
  4. Alicia: outgoing "Yes, we have gluten-free bread available!", read (✓✓)
  5. Patrick: incoming "Need more vegan options, please.", read
  6. Jessica: incoming "Nice, got it.", read
- None muted, pinned or verified. No online dots, typing or drafts. No archive row or stories bar (none visible in the frames). Hide any proxy, connection or "Updating" status.
- Server-config gates: folder tags Premium gate (client-side premium flag), dialog filters available offline, emoji status available offline.

Must work without network: the chat list render, folder tabs, tag pills, avatars (local files), and the emoji status.

Scripted interactions: none by the user (no taps, scrolls or typing). The scripted effect, at 60 fps:
- Dim in frames 2–29 (iOS) / 3–29 (Android).
- Highlight slots of 30 f starting at 32, 62, 92, 122 (in 13 f, hold 3 f, out 13 f) for Orders, Delivery, VIP, Feedback. Each scales the tab label ≈1.15–1.17× and colours it with the folder colour, scales the matching row pills ≈1.05×, and on Android also tints the header.
- Dim out 152–179.
- Hold 180–209.

This must be implemented as a demo hook in each app (or a post-production pass using masks for the tab label and pills).

New output spec: 780 × 1170 at 60 fps, a screen 402 pt wide on both platforms. Add the standard status bar (iOS: time, signal, Wi-Fi, battery; Android: per the Android skill, 10:30 with Wi-Fi and battery). No tap indicators exist in this clip, so none are required.

## 10. Localization

UI strings (from the language pack):
- iOS: "Edit", "Chats" (nav title), "All Chats" (default folder name), status bar time format.
- Android: "Telegram" (app title), "All Chats".
- Both: the "+N" overflow pill (numeric, follows locale digits), unread counters "2"/"1" and times "9:41" (locale time format; some locales use 24 h or other digits).

Content strings (need a translation per language):
- Folder names: Orders, Delivery, VIP, Feedback, Claim, the "E…" 6th folder, and the extra folders behind "+3". They appear both as tab labels and as uppercase tag pills.
- Contact names: Peter Parker, Sister, Rob, Alicia, Patrick, Jessica.
- Messages: "Delivery will be in 5 minutes.", "Can I order a custom cake?", "Loved the birthday cake design!", "Yes, we have gluten-free bread available!", "Need more vegan options, please.", "Nice, got it."

Length and timing notes:
- Longer folder names widen the tab strip. The highlighted tab (scaled ≈1.17×) must stay fully on screen, especially "Feedback" (5th tab, near the right edge, ending ~692 px of 720). In long languages it may be pushed off-screen, so the folder names must be chosen short enough or the strip pre-scrolled consistently (any scroll must be identical at start and end).
- Long folder names in pills may push more tags into "+N", which changes the counts. Keep the same visible set per row (Alicia: 3 pills + "+3").
- Message previews truncate with an ellipsis. Alicia's line is already full width.
- The timing does not depend on text length (no typing), so it stays fixed per language.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

What was checked:
- **ffprobe** (both): 720 × 1070, 60/1 fps, 210 frames read, duration 3.500 s. Matches §2.
- **Seam**: iOS 0.0226, Android 0.0714 (seam.txt). Matches §2/§6. first.png and last.png are visually identical on both platforms.
- **Motion onsets** (value > 0.3 after ≥ 10 frames ≤ 0.3; the value at frame N is the difference between frames N−1 and N):
  - iOS: onsets at 6 and 155. Frame 6 is the dim-in row #2 (start 2; the curve already rises from frame 3, at 0.24). Frame 155 is the dim-out row #20 (start 152). The four highlight slots stay below 0.05 on iOS, because only a label and a few small pills change. So they produce no onset, but motion.csv shows activity (0.01–0.04) exactly inside 32–44/47–59, 62–74/77–89, 92–104/107–119 and 122–134/137–149, with zeros in the holds 30–31, 45–46, 75–76, 90–91, 104–106, 150–151 and 181–209. All rows are consistent. There are no unexplained onsets.
  - Android: onsets at 3, 118 and 144. Frame 3 is the dim-in row #2. Frames 118 and 144 fall inside the VIP-return row #14 (107–119) and the Feedback-return row #18 (137–150). They come from the encoder's alternating ~0.02/~0.25/~0.45 pattern noted in §3, not from new events. Dim out (152) has no strict onset only because the 144 pulse came less than 10 frames earlier, but its 0.53 rise at 152 matches row #20. Per-region colour data (scripts/and_ft.txt) confirm the header and label change at 31 (Orders), 62, 92 and 121 (Feedback), peaks hold 43–46, and the return ends at 60/150. There are no unexplained onsets and no rows without motion.
- **Strings**: every visible string was compared on first.png and on f_00030, f_00042, f_00072, f_00102 and f_00132 of each platform: 9:41 / Edit / Chats 🍰 / compose (iOS), Telegram 🍰 (Android), All Chats, Orders, Delivery, VIP, Feedback, "E" peek (iOS only), the six names, the six previews, the 9:41 times, badges 2 and 1, and the pills DELIVERY, CLAIM, ORDERS, VIP, FEEDBACK and +3. All match §4 verbatim. No string errors were found.
- **Status bar / theme / region**: the iOS status bar (9:41, 4-bar signal, Wi-Fi, battery) is never dimmed. The Android top ≈60 px is plain header blue (81,125,163) with no content. Both clips use the light theme and show the top of the screen. Confirmed.
- **Assets**: six photo avatars, the 🍰 status, the compose / ≡ / search icons, green read checks, tag pills and status-bar glyphs. No wallpaper, stickers, media or extra emoji. Nothing is missing from §5.
- **iOS vs Android** (§7), spot-checked: the iOS nav bar stays light while the Android header fades to blue-grey and then tints pink, green, sky blue and lavender. Badges are blue on iOS and green on Android. iOS shows the "E" peek and Android has only 5 tabs, with "Feedback" ending at x≈700 (still fully on screen even when scaled). Android ORDERS is a darker red. Timing differences are within 1 frame. All confirmed.

What was wrong and what was corrected:
1. §2 iOS region said "5.5 chat rows". Frames show ≈5.75 (the sixth row is visible down to ≈105 of its ≈139 px). Corrected.
2. §2 Android region said "5.5 chat rows". On Android, all 6 rows are almost fully visible (Jessica's avatar, name and preview are complete, only ≈6 px are cut). Corrected. This matters for the remake crop: Android shows one more nearly complete row than iOS at the same output height.
3. No other errors were found in the timeline, strings, assets, loop or differences.


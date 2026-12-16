# faster_download — storyboard (iOS + Android)

Source clips: `premium_promo_videos/ios/faster_download.mp4`, `premium_promo_videos/android/faster_download.mp4`.
All frame numbers are SOURCE frame indices at 60 fps (frame N = N/60 s). Motion onsets come from motion.csv; line k of that file is the difference of frame k+1 against frame k, so a spike on line k means frame k+1 changed.

## 1. Summary

The clip demonstrates the Premium perk **Faster Download Speed** (no download speed limit). One private chat with "Garth Yates" (a Premium user, with a star badge) contains three big files: a 3.9 GB ZIP document, a 347.1 MB PDF with a thumbnail, and a 3.2 GB video (3:14). The user starts downloading the ZIP, then the PDF. Both progress rings fill and the "X MB / total" counters climb very fast: about 3.9 GB in about 3.7 s on iOS and 3.5 s on Android. The chat then scrolls to the video. Its download starts and streams (muted autoplay), reaching 3.2 GB in about 3 s. Each bubble is artificially **zoomed by about 1.2–1.3x with a soft drop shadow** while it downloads, so the viewer's eye is on the climbing byte counter. It shrinks back to normal size when the download finishes, or for the ZIP, earlier to make room for the next item. The viewer should notice that gigabytes download in seconds. An animated "racing duck" sticker in the chat (a duck driving a race car with a speedometer gauge) supports the "speed" theme. At the end the chat keeps scrolling. A fresh, undownloaded copy of the same messages scrolls into the start position, so the clip loops.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1170 × 1754 (= 390 pt × 584.7 pt @3x; aspect 2:3) |
| duration | 9.000 s |
| frame count | 540 (0–539) |
| fps | 60 |
| region | TOP of the phone screen (confirmed): status bar, navigation bar, then chat content. The bottom of the screen (input panel) is never visible. |
| status bar | visible. Left: "9:41". Right: cellular signal (4 bars, full), Wi-Fi (full), battery (full, no percentage). No notch or Dynamic Island drawn. |
| theme | light (Day/Classic). Nav bar is a light grey with a pink tint. Accent is indigo/periwinkle (#5B6BD8-ish). Outgoing bubbles are pale cream-yellow. |
| seam value | 2.46604 |
| loop clean | no. Content is about 1–2 px off (the final scroll is still settling at frame 539, motion ≈0.5), and the sticker phase differs slightly. |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 (= 360 dp × 537 dp @2x; aspect 2:3) |
| duration | 9.000 s |
| frame count | 540 (0–539) |
| fps | 60 |
| region | TOP of the phone screen (confirmed): status-bar strip, toolbar (action bar), then chat content |
| status bar | the strip is visible (about 0–44 px = 22 dp) in toolbar colour, but **empty**: no clock, no icons |
| theme | light. Toolbar/header is a slate blue-violet (#6674B0-ish) with white text and icons. Same wallpaper as iOS. Outgoing bubble is pale cream-yellow with olive ticks. |
| seam value | 2.94072 |
| loop clean | no. Same cause as iOS: the final scroll settles to within about 1–2 px, and the sticker phase differs. |

## 3. Timeline

Constant background motion for the whole clip: the animated sticker loops (its bursts cause the small motion onsets at frames ≈14–21 and ≈214–227 on both platforms, measured on the right half of the frame only) (about 3.0 s per cycle; its best self-match with frame 0 is at about frame 180, measured on iOS). From frame about 290 the video preview content also plays, muted. These cause the base motion level of about 0.2–0.6 in motion.csv. No tap indicator (ring, dot or finger) appears anywhere in either clip. Taps are only implied by the icon reacting and the bubble zooming.

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 37 | 0.62 s | Static hold on the chat. Top to bottom: ZIP bubble (download arrow, "3.9 GB"), incoming text bubble, outgoing "Wow! 3.9 GB!", racing-duck sticker, PDF bubble (thumbnail with download arrow), top of the video bubble (cloud icon, "3:14", "3.2 GB", cut by the bottom edge). | no | sticker animation |
| 2 | 38 | 0.63 | 57 | 0.33 s | Implied tap on the ZIP download button. The arrow animates (shrinks and morphs) into a progress spinner and X (frames 38–56). The subtitle "3.9 GB" is replaced by "… MB / 3.9 GB" (frames about 41–46, the text slides in). The **ZIP bubble zooms to about 1.27x** with a drop shadow, anchored at the left edge (frames 41–57; it grows over the incoming text bubble, which does not move). At frame 56 it reads "54 MB / 3.9 GB". | no (implied: arrow morph on the ZIP icon) | ZIP icon (arrow → X + ring), ZIP subtitle, ZIP bubble scale, sticker |
| 3 | 57 | 0.95 | 119 | 1.03 s | Hold, enlarged ZIP downloading. Progress ring grows. Counter: 107 MB (60), 268 MB (72), 437 MB (84), 594 MB (96), 762 MB (108). | no | ring, counter text, sticker |
| 4 | 120 | 2.00 | 133 | 0.22 s | ZIP bubble scales back to 1.0x, still downloading: 930 MB (120), "1.0 GB" (126), 1.1 GB (132). | no | ZIP bubble scale, counter, ring, sticker |
| 5 | 133 | 2.22 | 149 | 0.28 s | Hold, ZIP downloading (1.3 GB at 144). | no | ring, counter, sticker |
| 6 | 150 | 2.50 | 164 | 0.25 s | Implied tap on the PDF thumbnail's download arrow. Subtitle "347.1 MB" → "… MB / 347.1 MB" (text slides in from about 151). The arrow morphs into a spinner and X. 9 MB at 160, 25 MB at 164. ZIP is at 1.6 GB (156). | no (implied: arrow on PDF thumbnail) | PDF icon, PDF subtitle, ZIP counter/ring, sticker |
| 7 | 165 | 2.75 | 181 | 0.28 s | **PDF bubble zooms to about 1.28x** with a shadow, anchored left, overlapping the sticker area and the video bubble top. 42 MB (168), 68 MB (174), 93 MB (180). | no | PDF bubble scale, PDF ring/counter, ZIP counter, sticker |
| 8 | 181 | 3.02 | 240 | 0.98 s | Hold. Two parallel downloads. PDF: 101 MB (182), 144 (192), 194 (204), 245 (216), 296 (228), "347 MB / 347.1 MB" (240, ring full). ZIP: 2.0 GB (180), 2.3 (192), 2.5 (204), 2.8 (216), 3.0 (228), 3.3 GB (240). | no | rings, counters, sticker |
| 9 | 241 | 4.02 | 258 | 0.30 s | PDF download completes. The X-in-circle shrinks and fades (about 241–250). The subtitle "… / 347.1 MB" collapses to "347.1 MB" (about 246–258). The PDF bubble scales back to 1.0x (241–258). Meanwhile ZIP reaches 3.6 GB (252). | no | PDF icon, PDF subtitle, PDF bubble scale, ZIP counter, sticker |
| 10 | 252 | 4.20 | 269 | 0.30 s | ZIP download completes at normal scale. The ring fills. The X morphs into the white "document" glyph in the blue circle (258–264). The counter "3.7 GB / 3.9 GB" (258) collapses ("GB / 3.9 GB" at 264, "/ 3.9 GB" at 268). The scroll starts before the final label is visible. | no | ZIP icon, ZIP subtitle, sticker |
| 11 | 270 | 4.50 | 305 | 0.60 s | Programmatic scroll up by about 535 px (≈178 pt) with ease-out deceleration (peak at 272–275, tail to about 305). ZIP, text and part of the outgoing bubble leave under the nav bar. The PDF and the full video bubble become visible. The wallpaper stays fixed. **During the scroll (about 284–300)** the implied tap on the video's cloud-download icon happens: the subtitle "3.2 GB" → "… / 3.2 GB" (288), "102 MB / 3.2 GB" (292). The cloud icon morphs into a stop-square progress ring, a muted-speaker icon appears after "3:14" (296), and the **video bubble zooms to about 1.16x** (≈288–300). | no (implied: cloud icon top-left of the video) | whole message list, video chip (icon, text), video bubble scale, video content, sticker |
| 12 | 305 | 5.08 | 464 | 2.65 s | Hold with the enlarged video downloading and autoplaying muted. Counter: 308 MB (306), 396 (312), 572 (324), 749 (336), 925 (348), 1.1 GB (360), 1.3 (372), 1.5 (384), 1.7 (396), 1.9 (408), 2.1 (420), 2.3 (432), 2.5 (444), 2.7 (456), 2.8 (462). The remaining time counts down: 3:14 → 3:13 (by 360) → 3:12 (by 420). | no | video content (playing), video chip ring/counter/time, sticker |
| 13 | 465 | 7.75 | 483 | 0.32 s | Video download completes: 2.9 GB (466), 3.0 GB (470), 3.1 GB (≈473), "3.2 GB / 3.2 GB" (476, shrinking text). The chip collapses to "3:11 🔇" (482). The progress ring disappears. The video bubble scales back to 1.0x (465–483). | no | video bubble scale, chip, video content, sticker |
| 14 | 483 | 8.05 | 509 | 0.45 s | Hold. PDF, sticker and video (playing muted, "3:11") are visible. | no | video content, sticker |
| 15 | 510 | 8.50 | 539 | 0.50 s | Loop scroll: the list keeps scrolling up (peak 511–515, ease-out). Below the video, a **second copy** of the opening messages enters in their undownloaded state: ZIP "3.9 GB" with download arrow, text, "Wow! 3.9 GB!", sticker, PDF with arrow, video with cloud icon. It settles at the frame-0 layout at 539 (still about 0.5 motion). The clip cuts back to frame 0. | no | whole list, sticker(s), video content |

### Android
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 31 | 0.52 s | Static hold on the chat. Same message order as iOS. ZIP subtitle "3.9 GB ZIP". PDF "347.1 MB PDF". Video chip "3:14 / 3.2 GB" with a down-arrow, plus a ⋮ on the video. | no | sticker |
| 2 | 32 | 0.53 | 40 | 0.15 s | Implied tap on the ZIP download button. The download starts **before** the zoom: "40 MB / 3.9 GB" (34), 67 MB (36), 93 MB (38). The arrow shrinks into a spinner and X. | no (implied: ZIP icon) | ZIP icon, subtitle, sticker |
| 3 | 41 | 0.68 | 57 | 0.28 s | **ZIP bubble zooms to about 1.27x** with a shadow, anchored left: 148 MB (42), 229 MB (48), 333 MB (56). | no | ZIP bubble scale, ring, counter, sticker |
| 4 | 57 | 0.95 | 119 | 1.03 s | Hold, enlarged ZIP: 398 MB (60), 552 (72), 720 (84), 888 (96), 1.0 GB (108). | no | ring, counter, sticker |
| 5 | 120 | 2.00 | 133 | 0.22 s | ZIP scales back to 1.0x: 1.3 GB (120), 1.4 (126), 1.5 (132). | no | ZIP scale, counter, sticker |
| 6 | 133 | 2.22 | 151 | 0.30 s | Hold, ZIP downloading (1.7 GB at 144). | no | ring, counter, sticker |
| 7 | 152 | 2.53 | 164 | 0.20 s | Implied tap on the PDF thumbnail's download arrow: "9 MB / 347.1 MB" (154), 17 MB (156), 25 MB (158). The arrow morphs. ZIP 2.0 GB (156). | no (implied: PDF thumbnail arrow) | PDF icon, subtitle, ZIP counter, sticker |
| 8 | 165 | 2.75 | 181 | 0.28 s | **PDF bubble zooms to about 1.27x** with a shadow: 59 MB (166), 68 (168), 93 (174), 118 (180). | no | PDF scale, ring, counter, sticker |
| 9 | 181 | 3.02 | 237 | 0.95 s | Hold, parallel downloads. PDF: 169 (192), 220 (204), 270 (216), 321 (228), 338 MB (232). ZIP: 2.5 GB (180), 2.7 (192), 2.9 (204), 3.2 (216), 3.5 (228), 3.7 GB (234). | no | rings, counters, sticker |
| 10 | 238 | 3.97 | 244 | 0.12 s | PDF completes at the enlarged size. The subtitle becomes "347.1 MB PDF" (238). The ring is full around the X (motion spike 239–241). ZIP "3.9 GB / 3.9 GB" (240), then the subtitle "3.9 GB ZIP" (242). | no | PDF icon/subtitle, ZIP subtitle, sticker |
| 11 | 245 | 4.08 | 259 | 0.25 s | PDF X shrinks and fades. The PDF bubble scales back to 1.0x. Plain thumbnail, no icon. | no | PDF scale/icon, sticker |
| 12 | 246 | 4.10 | 268 | 0.37 s | ZIP finishes. The ring completes (≈250). The X shrinks (262). The circle shows a white document glyph (266–268). The subtitle stays "3.9 GB ZIP". | no | ZIP icon |
| 13 | 270 | 4.50 | 304 | 0.58 s | Programmatic scroll up by about 280 px (≈140 dp), ease-out. The outgoing bubble ends at the top edge. During the scroll (≈288–300) the implied tap on the video download arrow: the chip shows "… MB / 3.2 GB" with a speaker icon (288–290), "132 MB / 3.2 GB" (294), 190 MB (298). The arrow morphs into a stop-square ring and a muted icon appears. The **video bubble zooms to about 1.2x**. | no (implied: arrow on video chip) | list, video chip, video scale, video content, sticker |
| 14 | 304 | 5.07 | 477 | 2.88 s | Hold, enlarged video downloading and playing muted. 249 MB (302), 396 (312), 572 (324), 749 (336), 925 (348), 1.1 GB (360), 1.3 (372), 1.5 (384), 1.7 (396), 1.9 (408), 2.1 (420), 2.3 (432), 2.5 (444), 2.7 (456), 2.9 (468), 3.0 (470), 3.1 GB (476). **The time stays "3:14"**, with no countdown. | no | video content, chip ring/counter, sticker |
| 15 | 478 | 7.97 | 493 | 0.27 s | "3.2 GB / 3.2 GB" (480). The chip collapses to "3:14 🔇". The video bubble scales back to 1.0x. | no | video scale, chip, sticker |
| 16 | 493 | 8.22 | 509 | 0.28 s | Hold. | no | video content, sticker |
| 17 | 510 | 8.50 | 539 | 0.50 s | Loop scroll, identical in mechanism to iOS: the duplicate undownloaded copy of the opening messages scrolls up into the frame-0 layout. | no | list, sticker(s), video |

## 4. Screens & UI

One screen only: the private chat with Garth Yates, scrolled through. No menus, sheets, keyboard or input panel appear.

Elements in order (top → bottom):
- iOS: status bar → nav bar (back chevron + unread badge "2", centred title "Garth Yates" + blue Premium star, subtitle "online" in accent colour, round avatar photo on the right) → wallpaper.
- Android: empty status strip → toolbar (← back arrow, round avatar, "Garth Yates" + light star, "online", phone/call icon, ⋮ overflow) → wallpaper.
- Message list (incoming on the left, outgoing on the right):
  1. Incoming file bubble, ZIP: a round accent-coloured button with a white down-arrow (later X + ring, then a document glyph), name, size, time. Android shows ⋮ at top-right of the bubble.
  2. Incoming text bubble with a tail, grouped under the ZIP bubble.
  3. Outgoing text bubble with a tail, cream colour, double check marks (read).
  4. Animated sticker (racing duck), **outgoing** (right-aligned, directly under "Wow! 3.9 GB!"), no bubble. No time/check pill is visible on the sticker in either clip.
  5. Incoming file bubble, PDF, with a square thumbnail (black hole / accretion disk image) carrying a dark round overlay with a white download arrow. Android shows ⋮.
  6. Incoming video bubble (large, rounded, with a tail). Top-left dark translucent chip: download icon, duration and size. Centre: play button in a dark circle. Bottom-right time pill. Android: ⋮ top-right.
- Then (end of clip) a repeated copy of messages 1–6.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar clock | iOS |
| 2 | ui chrome | unread badge next to the back chevron | iOS |
| Garth Yates | content | nav/toolbar title (with Premium star badge) | both |
| online | ui chrome | nav/toolbar subtitle | both |
| SimulationFiles.zip | content | ZIP file name | both |
| 3.9 GB | ui (formatted size of content) | ZIP subtitle, idle | iOS |
| 3.9 GB ZIP | ui (size + extension) | ZIP subtitle, idle/done | Android |
| "54 MB / 3.9 GB" … "3.7 GB / 3.9 GB" (see timeline) | ui (progress format "%@ / %@") | ZIP subtitle while downloading | iOS |
| "40 MB / 3.9 GB" … "3.9 GB / 3.9 GB" | ui | ZIP subtitle while downloading | Android |
| 9:41 | ui (message time) | every bubble's timestamp | iOS |
| 10:30 | ui (message time) | every bubble's timestamp | Android |
| Latest gravitational wave observatory test data | content | incoming text bubble (wraps after "wave") | both |
| Wow! 3.9 GB! | content | outgoing text bubble | both |
| SimulatedDwarfBH.pdf | content | PDF file name | both |
| 347.1 MB | ui | PDF subtitle, idle/done | iOS |
| 347.1 MB PDF | ui | PDF subtitle, idle/done | Android |
| "9 MB / 347.1 MB" … "347 MB / 347.1 MB" | ui | PDF subtitle while downloading | iOS |
| "9 MB / 347.1 MB" … "338 MB / 347.1 MB" | ui | PDF subtitle while downloading | Android |
| 3:14 | content-derived ui (video duration) | video chip line 1, idle | both |
| 3.2 GB | ui | video chip line 2, idle | both |
| "102 MB / 3.2 GB" … "3.2 GB / 3.2 GB" | ui | video chip line 2 while downloading | both (Android from 132 MB) |
| 3:13, 3:12, 3:11 | ui (remaining playback time) | video chip while streaming / after | iOS only |
| 🔇 (muted speaker icon) | icon | after the time in the video chip during streaming | both |
| 9:41 / 10:30 | ui | time pill on the video | iOS / Android |

## 5. Assets

| asset | type | description | animated? | where used | platform | bundled vs custom |
|---|---|---|---|---|---|---|
| Garth Yates avatar | avatar (photo) | Young man, dark wavy/curly hair, serious look, dark jacket over a white turtleneck/collar, warm blurred bokeh background (orange/brown). Circular crop. | no | nav bar right (iOS) / toolbar left of name (Android) | both | custom content (needs a photo file) |
| Premium star badge | icon | Premium star next to the name (blue on iOS, light lavender on Android) | no in clip | title | both | Telegram bundled |
| Racing duck sticker | sticker (animated, TGS/Lottie most likely) | Yellow duck (Utya-style) with an orange beak, smiling with closed eyes, driving a pink/blue/purple Formula-style race car with black wheels. An orange speedometer needle with a dial and a blue→pink gauge arc above. Smoke puffs and yellow stars appear. Loop of about 3 s. | yes | outgoing sticker (right side) under "Wow! 3.9 GB!" | both | Exact sticker set unknown: likely a Telegram-made sticker (Utya duck family), but this must be confirmed. Needs the .tgs file. |
| Wallpaper | wallpaper (pattern + gradient) | Telegram-style "math formulas" doodle pattern (formulas, geometry shapes, "R2L²", "√2a", "cos2x", "π=3.14", "log", etc.) in a darker tint of the gradient, over a multi-colour gradient: teal/cyan top-left → violet/purple top-right → pink middle → yellow-orange bottom-right. Fixed (does not scroll). | no | chat background | both | Telegram built-in pattern wallpaper (math pattern). Exact gradient colours and pattern intensity are not known; it could be a custom gradient setting. |
| PDF thumbnail | photo | Square image of a black hole: a black sphere at upper left, with a glowing orange/gold accretion disk with spiral detail lower right and a small bright point | no | PDF file bubble thumbnail | both | custom content (PDF with this preview) |
| Video | video | Black-hole/accretion-disk render: a cream/white swirling disk curving around a dark centre with a rainbow-ish lensing arc on a dark starry sky. Plays slowly while streaming. 3:14 long, 3.2 GB. | yes (plays muted) | video message | both | custom content (needs the video file plus thumbnail. A 3.2 GB real file is not needed if the demo fakes the size.) |
| ZIP document | file (no preview) | "SimulationFiles.zip", 3.9 GB, shown as a generic file icon | – | file bubble | both | custom content (fake size) |
| Download arrow, X/cancel, progress ring, document glyph, cloud-download icon (iOS), stop-square streaming icon, muted-speaker icon, play button, read double-check, back chevron/arrow, call icon, ⋮ menu | icons | standard message/media UI | some (progress ring, morph animations) | bubbles, chips, nav | both | Telegram bundled |

## 6. Loop

- The seam is 2.47 (iOS) and 2.94 (Android), so neither loop is perfect (a clean loop needs ≤0.5). Frames 0 and 539 show the same layout and the same undownloaded states. The differences are:
  - the final scroll has not fully settled at 539 (motion ≈0.5–0.8 in the last frames), so content is about 1–2 px off;
  - the sticker's animation frame differs slightly;
  - the video preview frame differs.
- How the original loops: the chat holds the opening message block **twice**. The clip downloads the first copy, then scrolls up past the video until the untouched second copy sits exactly where the first one was at frame 0. The cut back to frame 0 is then invisible apart from the issues above.
- Requirements for the remake:
  1. The end state must equal the start state. The block in view must be undownloaded:
     - ZIP with arrow and "3.9 GB" / "3.9 GB ZIP";
     - PDF with arrow and "347.1 MB" / "347.1 MB PDF";
     - video with download icon, "3:14" and "3.2 GB", at its first frame, paused;
     - same scroll offset to the pixel. The nav bar is identical and the status bar is static.
  2. Scenario options:
     - (a) Seed two identical blocks of the six messages, with the second block's media also undownloaded, and do a final scroll that lands exactly one block-height further. On a static wallpaper the frame then matches. The scroll must settle fully before the last frame, or the last scroll frame must be designed to land on frame 0 (for example, end the ease at frame 539 = the offset of frame 0 minus one step).
     - (b) Alternatively, reset the downloaded media to "not downloaded" offscreen in demo mode while scrolled away, then scroll back. A scroll back would look different from the original's "continue forward" motion, so option (a) is closer to the original.
  3. Sticker phase: the clip is 540 frames. A 3.0 s sticker loop (≈180 frames) gives exactly 3 cycles, so the sticker matches if its playback starts at frame 0 of the recording and the copy visible at the end is in the same phase. In the real app the second sticker instance starts playing when it becomes visible. Demo mode must force both instances to the same, time-based phase, or the clip will seam.
  4. Video: the first copy plays during download. The second copy must show the same still thumbnail/first frame as at frame 0 (autoplay must not start for it before the loop point).

## 7. iOS vs Android

- Scenario and order are identical: ZIP → PDF → scroll → video → loop scroll. Scroll timings (270–305, 510–539) and ZIP zoom timings (41–57 expand, 120–133 shrink) match frame for frame.
- ZIP download start: Android about frame 32 (the counter is already running before the zoom). iOS arrow starts about 38, with the counter about 41–46.
- Speed: Android shows larger values at the same frame (ZIP 1.0 GB at 108 vs iOS 762 MB). Android ZIP completes about frame 240 vs iOS about 258–264. Android PDF completes at 238 vs iOS 240.
- PDF zoom: both expand 165–181. Shrink is 245–259 on Android vs 241–258 on iOS.
- Video: both zoom during the scroll. Android shrinks 478–493 vs iOS 465–483 (≈13 frames later). Both end at "3.2 GB / 3.2 GB" at about 476–480.
- Video time: iOS counts down 3:14 → 3:13 → 3:12 → 3:11. Android stays at 3:14.
- Wording: Android subtitles append the extension ("3.9 GB ZIP", "347.1 MB PDF"). iOS shows the size only.
- Times: 9:41 (iOS) vs 10:30 (Android).
- Scroll distance: iOS about 535 px (≈178 pt). Android about 280 px (≈140 dp). On Android the outgoing bubble stays partly visible at the top after the scroll.
- Chrome:
  - Status bar: iOS has a full status bar; Android has an empty strip.
  - Title: iOS centres it with the avatar on the right and a "2" back badge. Android left-aligns it with the avatar, plus call and ⋮ buttons.
  - File bubbles: Android has ⋮ menus on the file and video bubbles.
  - Video chip icon: cloud-download on iOS, plain down-arrow on Android.
  - File names: iOS draws them in the accent colour (indigo); Android draws them in black/near-black bold. Android's ZIP button is a lighter periwinkle than iOS's indigo.
  - Video bubble: iOS has a bubble tail at the bottom-left; Android's video bubble has no tail (rounded corners only).
- Zoom: video zoom is about 1.16x on iOS and about 1.2x on Android. File bubble zoom is about 1.27x on both.

## 8. Old-design elements

- iOS:
  - The nav bar is an opaque light grey (pink tint) with a hairline. Current iOS Telegram (iOS 26 "liquid glass" style builds) uses a translucent/glass nav bar with floating glass buttons: back button in a glass capsule, avatar in a glass circle, title possibly in a glass pill. Exact current look: verify in telegram-ios-master.
  - Back chevron with a "2" badge: style differs in current builds.
  - Bubble shapes, tails, file-bubble layout (round 44 pt button + title in accent colour + size + time) and the "X MB / Y GB" format: likely similar, but radii and fonts may have changed (unknown).
  - The cloud-download icon on the video chip and the streaming stop-square icon may have been replaced (unknown).
  - Status bar: the old clip has no Dynamic Island area; the 402 pt target device has one.
- Android:
  - The toolbar is a solid coloured action bar with ←, avatar, name, call and ⋮. Current tmessages builds have a redesigned (possibly glass/blurred) header. Verify.
  - The ⋮ menu dots inside file bubbles were removed or changed in newer Android designs (unknown).
  - Empty status strip: the remake must show a standard Android status bar (requirement: "standard status bar").
  - Roboto fonts and sizes may differ.
- Both:
  - The zoom-in/zoom-out of downloading bubbles with a drop shadow is **not app behaviour**. It was a post-production (After Effects) emphasis and must be re-added in post, or implemented as a demo-mode effect.
  - Download progress speeds are faked.
  - Width: the old iOS clip is 390 pt and Android 360 dp; the requirement is 402 pt / 402-equivalent.
  - The sticker and wallpaper are probably unchanged assets.

## 9. Demo-mode requirements

- Account and peer:
  - Account can be non-Premium or Premium. The clip shows a Premium user's speed, so for the realistic "no limit" message the demo should show the self account as Premium (no visible indicator in-frame).
  - Peer "Garth Yates": Premium (star badge), status "online", avatar photo. Private chat.
  - iOS back-button badge "2": requires 2 unread messages in other chats (seed those chats, or force the badge).
- Messages, in order (incoming unless noted):
  1. document SimulationFiles.zip, size 3,900,000,000 B or similar so that "3.9 GB" is displayed, no thumbnail;
  2. text "Latest gravitational wave observatory test data";
  3. outgoing text "Wow! 3.9 GB!", read (double check);
  4. outgoing sticker (racing duck), sent by the self account (no visible time pill on it in the original);
  5. document SimulatedDwarfBH.pdf, 347.1 MB, with thumbnail;
  6. video, 3:14 duration, 3.2 GB, with thumbnail, streamable.
  All timestamps 9:41 (iOS) / 10:30 (Android). Then a **second identical copy of 1–6** (newer) for the loop.
- Settings:
  - auto-download OFF for files and videos;
  - autoplay videos ON (muted inline playback during streaming);
  - chat wallpaper = math pattern + 4-colour gradient as described;
  - light theme.
- Offline functionality:
  - simulated downloads with scripted progress (bytes/sec curve matching the timeline), with real UI progress states (arrow → ring+X → done glyph or thumbnail);
  - video streaming playback from a local file while "downloading";
  - sticker animation from the local file.
  - No network. No "slow download" toast or premium upsell may appear.
- Scripted interactions (both platforms, frames at 60 fps):
  - tap the ZIP download button at about frame 32–38;
  - tap the PDF thumbnail arrow at about 150–152;
  - programmatic scroll at 270 by one "PDF+video" distance (ease-out, about 35 frames);
  - tap the video download icon at about 286–290 (during the scroll's tail, or right after it);
  - final scroll at 510 by exactly one message-block height, settling by 539.
  - Taps must be visualised with a tap indicator (requirement), so include a touch circle at each tap point.
- Download completion targets:
  - ZIP 3.9 GB in about 3.6 s, done about frame 245–258;
  - PDF 347.1 MB done about 238–240;
  - video 3.2 GB done about 476–480.
- Bubble zoom (post-production or a demo hook):
  - ZIP 41–57 up, 120–133 down;
  - PDF 165–181 up, 241–258 down;
  - video ≈288–300 up, 465–483 down;
  - scale ≈1.27 (files) / ≈1.16–1.2 (video), anchored at the bubble's left edge, with a soft shadow.

## 10. Localization

- UI strings (language pack):
  - "online";
  - size and progress formats: "%@ / %@" for the progress counter; units "MB", "GB" and the decimal separator ("3.9" vs "3,9"); Android's "%size% %EXT%" format ("3.9 GB ZIP", "347.1 MB PDF");
  - time format (9:41 / 10:30: 24h vs 12h, which is locale-dependent; the status bar on iOS stays 9:41);
  - video duration format "3:14";
  - unread badge digits (locale digits for Arabic/Persian if the app localizes them).
- Content strings (need a translation per language):
  - "Garth Yates" (contact name: localize or transliterate per market);
  - "Latest gravitational wave observatory test data";
  - "Wow! 3.9 GB!" (keep the number, localize the decimal separator and unit to match the UI);
  - file names "SimulationFiles.zip" and "SimulatedDwarfBH.pdf" (may be kept in English or localized; decide per language).
- Length/timing notes:
  - The incoming text wraps to 2 lines in English. A longer translation (German, Russian, etc.) may wrap to 3 lines. That moves everything below and changes the scroll distance and the loop block height. Script the scroll distances from measured layout, not fixed pixels.
  - Longer file names may truncate or wrap.
  - The progress counter text widens the bubble while downloading ("3.7 GB / 3.9 GB"), and locale formats change its width.
  - Right-to-left languages (Arabic, Persian, Hebrew) mirror the bubble sides and the chip layout.

## 11. Verification

Checked independently against motion.csv, the native frames (f_00000, 00084, 00216, 00264, 00360, 00498 on both platforms; iOS contact sheet 003; Android contact sheet 005), extra crops, and ffprobe on both originals.

- **Format (ffprobe):** iOS 1170×1754, Android 720×1074, both 60/1 fps, 9.000 s, 540 frames. Correct. Seam values (iOS 2.46604, Android 2.94072) match seam.txt. Region TOP, light theme, iOS 9:41 status bar and empty Android status strip are all confirmed.
- **Motion onsets** (above 0.3 after ≥10 quiet frames):
  - iOS: 14 and 34.
  - Android: 15, 35, 73, 120 and 215.
  - 34/35 is the ZIP tap (iOS row 2 at 38; Android row 2 at 32). Android 73 falls inside the enlarged-ZIP hold, where the counter and ring change. Android 120 is the ZIP scale-back.
  - 14/15 and 215 had no row. A right-half-only measurement attributes them to sticker bursts; the timeline note now says so.
  - The left half also shows isolated one-frame luma jumps (iOS 17 and 27, Android 18–28) with no visible change in the frames. They are likely encoder or preview-frame artefacts, not a beat.
  - Every timeline row has matching motion. The big spikes line up with the rows: scrolls 270 and 510, PDF shrink 241–258 / 245–259, video shrink 465–483 / 478–493.
- **Strings:** all strings were compared verbatim and are correct. That covers the names, "online", file names, sizes with and without the extension, both message texts, 9:41 / 10:30, the "2" badge, and the counters. Spot checks: iOS 437 MB at 84, 2.8 GB + 245 MB at 216, 220 MB at 300, 3:13 at 360, 3:11 at 498. Android 720 MB at 84, 3.2 GB + 270 MB at 216, "3.9 GB ZIP" at 264, 3:14 at 360 and at 498.
- **Errors found and corrected:**
  1. The racing-duck sticker is **outgoing** (right-aligned), not incoming. Fixed in §4, §5 and §9.
  2. Visual differences that were missing, now added to §7:
     - iOS file names are accent-coloured, Android's are black;
     - Android's ZIP button is a lighter tint;
     - the iOS video bubble has a tail and Android's does not.
  3. Sticker-driven onsets at ≈14 and ≈215 are now explained in the timeline note.
- **Assets:** no missing asset found. The PDF thumbnail is the same image before and after download (only the dark arrow overlay goes away), so a single thumbnail is enough. The video plays slowly, at about 30 fps content (every other frame changes), while streaming. The wallpaper is fixed during the scrolls (confirmed).
- **iOS vs Android claims:** spot-checked on the frames and confirmed:
  - 3:14 countdown on iOS only;
  - extension suffix on Android;
  - ⋮ menus on Android;
  - cloud vs down-arrow chip icon;
  - after the first scroll Android keeps "Wow! 3.9 GB!" at the top, while iOS shows the sticker at the top;
  - the loop scroll brings an undownloaded duplicate (Android sheet 005, frames 516–528).


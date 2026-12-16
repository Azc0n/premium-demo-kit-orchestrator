# more_upload — storyboard (Premium: "Upload Size 4 GB")

## 1. Summary
The clip shows the Premium limit of 4 GB per uploaded file. It opens on a group chat. An incoming 4 GB video from Alicia (Statue of Liberty / Manhattan drone footage) is streaming while it downloads, and a draft caption sits in the composer. The video's progress pill ("0:05 · 1,4 GB / 4 GB") zooms in so the "4 GB" total is large and bold, then zooms back out. A custom animated duck sticker above it shows a duck in a crane hoisting a file labelled "4 GB". The attachment sheet then opens on Gallery and switches to the File tab. In "Recently sent files", the size "4 GB" of **Presets.zip** pulses large, in bold with a purple gradient. Presets.zip is picked, the sheet closes, and the file is sent with the draft as its caption. The chat scrolls to the bottom and shows the replies already above it ("4 GB?" from Arthur, a whale sticker, Mario's "Big city, bigger files 🤩") and the new outgoing file bubble "Presets.zip · 4 GB". The chat then scrolls back up and the caption is retyped quickly, which loops to the start. The viewer should notice three things: files of **4 GB** can be sent, "4 GB" is emphasised three times (pill, sticker, file list), and the file goes out like any normal attachment.

## 2. Format
| | iOS | Android |
|---|---|---|
| Pixel size | 1170 × 1754 (= 390 pt × 584.7 pt @3x) | 720 × 1074 (= 360 dp × 537 dp @2x) |
| Duration | 6.500 s | 6.500 s |
| Frame count | 390 (0–389) | 390 (0–389) |
| fps | 60 | 60 |
| Region | BOTTOM of the screen: chat history plus composer and home indicator. Attachment sheet over it in the middle part. Placement fact CONFIRMED | BOTTOM of the screen: chat history plus composer and the 3-button system navigation bar (‖‖‖ ○ ‹, light grey). CONFIRMED |
| Status bar | Not visible (no top of screen) | Not visible |
| Theme | Light (day). Default blue→green gradient wallpaper with the "math" doodle pattern | Light (day), same wallpaper |
| Seam (first vs last) | 2.57 | 2.35 |
| Loop clean | Visually continuous, not pixel-identical. Seam 2.57 is about one normal step of the ongoing motion (motion.csv ≈2.6–2.8 at frames 386–388). Frame 389→0 adds the final 🎉 to the draft, ticks the timer 0:04→0:05 and advances the video and sticker. No jump | Same (2.35) |

## 3. Timeline
Source frame indices at 60 fps. Both clips use the same template: the motion profiles match frame for frame (onsets detected by the >0.3-after-10-quiet-frames rule: iOS f168, f180, f252, f264; Android f180, f264; the iOS-only f168 is a gallery-refresh blip). Note that the sheet dismissal already starts at f271 on both platforms (motion 5.1), overlapping the row selection. No tap indicator (ring or circle) appears anywhere in either original. Taps are implied by the UI reacting.

### iOS
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 5 | 6 | Start state. Chat is scrolled up: duck sticker (close-up pose) at top, Alicia's video bubble below it with pill "0:05 / 1,4 GB / 4 GB" and caption "Went to NYC and got plenty of stock footage" (2nd line cut by the composer). Composer holds the 3-line draft ending in 🎉 (🎉 appears exactly at frame 0). Paperclip on the left, blue round send arrow on the right | no | Video playback (drone pan); duck sticker begins zoom-out; progress ring spins; 🎉 animated emoji |
| 2 | 6 | 0.10 | 33 | 28 | Download pill on the video zooms in (custom effect). It grows from its normal size to about 2× around its top-left anchor, and the "4 GB" total becomes much larger and bold ("1,5 GB / **4 GB**"). Peak size about f30–36. Sticker: camera pulls back from the duck to show it in a crane cab (f12), the crane hook lowers a blank file (f24), "4 GB" appears on the file with yellow sparkle stars (f36) | no | Pill scale; progress text 1,4→1,7 GB (1,5 @3, 1,6 @15, 1,7 @27); ring; duck/crane sticker; video |
| 3 | 34 | 0.57 | 57 | 24 | Pill held zoomed: "0:05 / 1,8 GB / 4 GB" (1,8 @39, 1,9 @51). Sticker: the "4 GB" file swings on the crane and the stars twinkle out (f48 shows the label mid-flip) | no | Sticker, ring, counters, video |
| 4 | 58 | 0.97 | 72 | 15 | Pill zooms back to normal size (f60 still large with "0:06 / 2,0 GB / 4 GB", f66 smaller, f72 normal "0:06 / 2,0 GB / 4 GB") | no | Pill scale, counters, sticker, video |
| 5 | 73 | 1.22 | 123 | 51 | Hold on the chat. The sticker idles (crane with the "4 GB" file hanging; it runs at 30 fps, so motion alternates 0/0.6). Counters: 2,1 GB @75, 2,2 @96, 2,3 @108, 2,4 GB and 0:07 @120 | (remake: tap on the paperclip at the end of this hold, about f118–123) | Sticker, ring, counters, video |
| 6 | 124 | 2.07 | 149 | 26 | Attachment sheet slides up from the bottom and covers the composer and the chat (top edge at about y≈400 px at f132, then the sheet expands to full height: header at the very top of the frame, y≈0, by about f146–150). Header "Cancel · Gallery · 🔍". Gallery grid with camera-preview cell. Bottom tab bar "Gallery (selected, blue) · File · Location · Contact". Behind it the pill reads "0:07 / 2,5 GB / 4 GB" (f122–126) | no (implied tap on the paperclip) | Sheet position (ease-out spring) |
| 7 | 150 | 2.50 | 179 | 30 | Hold on the Gallery tab. Single-frame blips in motion at f156 (1.2) and f168 (0.8) with no visible UI change (gallery cell or video thumbnail refresh); f180 is the start of the tab switch | (remake: tap on the "File" tab at about f175–179) | — |
| 8 | 180 | 3.00 | 209 | 30 | Switch to the File tab. The Gallery grid slides off to the left and the file list slides in from the right. Title cross-fades "Gallery"→"File" (f182–186). The tab highlight moves from Gallery to File (f186). Settles about f205–209 | no (implied tap on the File tab) | Page slide, title cross-fade, tab-icon tint |
| 9 | 210 | 3.50 | 214 | 5 | Hold on the File tab: "Select from Gallery", "Select from iCloud", "RECENTLY SENT FILES", Presets.zip 4 GB, Budget2022.doc 15 KB, Contest.zip 63 MB, Telegram.apk 64,4 MB, DataClustering.zip 515 MB | no | — |
| 10 | 215 | 3.58 | 263 | 49 | Custom emphasis: the size label "4 GB" under Presets.zip grows, turns bold and fills with a purple→lilac gradient that shimmers (f216 slightly larger and purple-grey, f228–252 full size about 2× with gradient, shrink starts f252 (motion onset 0.32), f258 shrinking, f264 colour snaps back to grey (motion 0.49) while still slightly enlarged, normal size by about f266–270). The rest stays static (motion ≈0.1) | no | The "4 GB" label only (scale, weight, colour) |
| 11 | 264 | 4.40 | 269 | 6 | Short hold (label finishes shrinking to normal) | (remake: tap on the Presets.zip row at about f266–270) | "4 GB" label settle |
| 12 | 270 | 4.50 | 275 | 6 | Selection. f270 is still static. From f271 the whole sheet already starts sliding down (motion 5.1) while the row reacts: the Presets.zip "zip" icon morphs into a round badge (f272), at f273 it is a green circular file icon and the row ("Presets.zip / 4 GB") lifts out of the list and stays near the top while the sheet moves away under it, leaving an empty slot | no (implied tap on the row) | Sheet slide-down start, row icon morph, row lift |
| 13 | 276 | 4.60 | 304 | 29 | Send transition. The sheet continues sliding down and out (f276 top edge at y≈580, f280 lower, gone by about f292). The lifted file morphs into the outgoing green bubble "Presets.zip · 4 GB" with caption and "9:41 ✓✓", and flies to the bottom right. The chat scrolls down from the duck/video position to the bottom, revealing Arthur's reply "4 GB?", the whale sticker, Mario's reply "Big city, bigger files 🤩" and the outgoing bubble last. Composer resets to the empty "Message" field (paperclip · Message · sticker icon · mic). Pill shows 0:09 / 3,7 GB (f276) and 3,8 GB (f280) | no | Sheet, flying bubble, chat scroll, composer reset, whale sticker starts |
| 14 | 305 | 5.08 | 359 | 55 | Hold on the final chat (Arthur reply at top, partly cut; whale sticker; Mario's reply; outgoing Presets.zip bubble; empty composer). The whale sticker animates (opens mouth, waves its fin, water spout, sparkles). 🤩 and 🎉 custom emoji animate | no | Whale sticker, 🤩, 🎉 |
| 15 | 360 | 6.00 | 389 | 30 | Rewind to start (loop return). f361: the 🎉 in the outgoing bubble disappears. From f362 the composer is retyped very fast with ease-out: "H" @362, "Her" @363, "Here’s" @364, "Here’s 4 GB of" @365, "…editing p" @366, "…sh" @367, "should mak" @368, "…thin" @369, "…things e" @370, "…easie" @371, "easier / fo" @372, "for y" @373, "for you" @374, "for your" @375, "for your ne" @376, "nex" @377, "next" @378–379, "v" @380, "vi" @381, "vid" @382–383, "vide" @384–385, "video" @386–389 (🎉 added at f0). The mic morphs into the blue send arrow (f363–366). At the same time the chat scrolls back up (content moves down) to the start position: whale, Mario and the outgoing bubble leave the screen, then the video plus Arthur's reply appear (f366–374). The duck sticker re-enters at the top in its close-up pose (f374–389). Pill reads "0:04 / 1,3 GB" (f374–378) and "1,4 GB" (f382–389). Motion peaks at 35 (f365) and decays to 2.6 (f388) | no | Chat scroll, typed text, composer height, send button, sticker, video, counters |

### Android
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 5 | 6 | Start state, same as iOS: duck sticker, Alicia's video with pill "0:05 / 1,4 GB / 4 GB", caption cut by the composer. Composer: smiley/sticker icon on the left, 3-line draft with 🎉, light-blue paper-plane send icon (no circle) on the right. **No paperclip visible** (hidden while text is typed). 3-button nav bar below | no | Video, sticker, ring, 🎉 |
| 2 | 6 | 0.10 | 33 | 28 | Pill zooms in, "4 GB" large and bold (identical to iOS) | no | Pill scale, counters, sticker, video |
| 3 | 34 | 0.57 | 57 | 24 | Hold zoomed | no | Sticker, counters, video |
| 4 | 58 | 0.97 | 72 | 15 | Pill zooms back to normal | no | Pill, counters |
| 5 | 73 | 1.22 | 123 | 51 | Hold. Counters 2,1→2,4 GB, 0:06→0:07 | (remake: tap the attach button, about f118–123) | Sticker, counters, video |
| 6 | 124 | 2.07 | 149 | 26 | Android attach bottom sheet slides up (white, rounded top, drag handle). Grid of gallery photos, first cell is the camera preview with a white camera icon in the centre. Bottom row of coloured circular buttons "Gallery (selected, blue ring) · File · Location · Poll · Mu…" (5th cut by the screen edge). Sheet expands to the top of the frame about f144 | no | Sheet position and expansion |
| 7 | 150 | 2.50 | 179 | 30 | Hold on Gallery (single blip at f156, 1.1; no f168 blip on Android) | (remake: tap "File", about f175–179) | — |
| 8 | 180 | 3.00 | 209 | 30 | Switch to File: grid slides left, file list slides in from the right. Selection ring moves from Gallery to File (f190) | no | Page slide, button rings |
| 9 | 210 | 3.50 | 214 | 5 | Hold on File: Internal Storage, Telegram, Gallery, "Recently sent files", Presets.zip 4 GB, Budget2022.doc 15 KB, Contest.zip 63 MB, Telegram.apk (cut) | no | — |
| 10 | 215 | 3.58 | 263 | 49 | "4 GB" under Presets.zip pulses large, bold, purple gradient with shimmer (same as iOS) | no | The "4 GB" label |
| 11 | 264 | 4.40 | 269 | 6 | Short hold | (remake: tap the Presets.zip row, about f266–270) | — |
| 12 | 270 | 4.50 | 275 | 6 | Selection. From f271 the sheet starts sliding down (motion 5.1). The yellow file circle turns into a green round file icon and the row shifts/lifts (f272–273, "Presets.zip / 4 GB"); the button labels of the bottom row fade at f273 | no | Sheet start, row |
| 13 | 276 | 4.60 | 304 | 29 | Sheet continues sliding down (f276 top edge at y≈350 of 1074). The file flies into the outgoing bubble. Chat scrolls to the bottom (Arthur "4 GB?", whale, Mario, outgoing). Composer resets to "☺ Message 📎 🎤" | no | Sheet, bubble, scroll, composer |
| 14 | 305 | 5.08 | 359 | 55 | Hold on the final chat. Whale sticker and emoji animate | no | Whale, 🤩, 🎉 |
| 15 | 360 | 6.00 | 389 | 30 | Rewind: chat scrolls back up while the draft is retyped quickly (same per-frame text as iOS). Paperclip and mic swap to the send arrow. Duck re-enters at the top | no | Scroll, text, send button, sticker, video, counters |

## 4. Screens & UI
Screens in order (both platforms): **group chat (scrolled up, draft typed)** → **attachment sheet, Gallery tab** → **attachment sheet, File tab** → **group chat (scrolled to bottom, file sent)** → **group chat rewinding to the start**.
No navigation bar, chat title or status bar is ever visible. The group's name and member count cannot be determined.

| text | kind | where | platform |
|---|---|---|---|
| 0:05 (also 0:04, 0:06, 0:07, 0:09) | content (playback position) | Download pill, top-left of the video bubble | both |
| 1,4 GB / 4 GB (1,3 → 3,8 GB over the clip; comma decimal separator) | content / UI format | Download pill | both |
| Went to NYC and got plenty of stock footage | content | Caption of Alicia's video message | both |
| 9:41 | content (time) | Every bubble's timestamp | both |
| Here’s 4 GB of editing presets,⏎should make things easier⏎for your next video 🎉 | content (draft, explicit line breaks, typographic apostrophe) | Composer, and later the caption of the outgoing file | both |
| Cancel | UI | Attachment sheet header, left | iOS |
| Gallery | UI | Sheet header title (Gallery tab) and tab label | iOS |
| File | UI | Sheet header title (File tab) and tab label | iOS |
| Location | UI | Tab label | iOS |
| Contact | UI | Tab label | iOS |
| 0:09, 0:21 | content | Video-duration badges on gallery cells 2 and 6 | iOS |
| Select from Gallery | UI | File tab, first row (blue) | iOS |
| Select from iCloud | UI | File tab, second row (blue) | iOS |
| RECENTLY SENT FILES | UI | File tab section header | iOS |
| Gallery | UI | Attach button label | Android |
| File | UI | Attach button label | Android |
| Location | UI | Attach button label | Android |
| Poll | UI | Attach button label | Android |
| Mu… (Music, cut by the screen edge) | UI | Attach button label | Android |
| Internal Storage / Browse your file system | UI | File tab row 1 | Android |
| Telegram / Browse the app's folder | UI | File tab row 2 | Android |
| Gallery / To send images without compression | UI | File tab row 3 | Android |
| Recently sent files | UI | File tab section header | Android |
| Presets.zip / 4 GB | content | Recent file row 1 (the one sent) | both |
| Budget2022.doc / 15 KB | content | Recent file row 2 | both |
| Contest.zip / 63 MB | content | Recent file row 3 | both |
| Telegram.apk / 64,4 MB | content | Recent file row 4 (size cut on Android) | iOS (name only on Android) |
| DataClustering.zip / 515 MB | content | Recent file row 5 | iOS |
| zip / doc / apk | UI (file-type icon label) | File icons | iOS |
| Arthur | content (name) | Sender name in Arthur's reply bubble, and the quote author in Mario's reply | both |
| Alicia | content (name) | Quote author in Arthur's reply | both |
| Went to NYC… | content (quote preview, truncated) | Arthur's reply quote, with a video thumbnail | both |
| 4 GB? | content | Arthur's message, and quoted in Mario's reply | both |
| Mario | content (name) | Sender name of Mario's reply | both |
| Big city, bigger files 🤩 | content | Mario's message | both |
| Presets.zip / 4 GB | content | Outgoing file bubble title and size (green) | both |
| ✓✓ | UI | Outgoing bubble status (read) | both |
| Message | UI | Composer placeholder (end state) | both |

UI elements:
- Group chat. Incoming white bubbles show the sender name in colour (Arthur purple, Mario orange) and an avatar beside the last bubble of a sender group. Outgoing bubbles are light green (iOS #E1FEC6-like, Android similar) with a green file circle.
- Alicia's video message: a large rounded media bubble with an autoplaying streamed video and a translucent dark pill holding a circular progress ring, a stop square, the time and "x GB / 4 GB".
- The duck sticker above the video: its sender cannot be determined because no avatar or bubble is visible for it.
- iOS composer, start: paperclip, rounded white field, blue circular ↑ send. End: paperclip, "Message" field with a sticker icon inside, mic.
- Android composer, start: sticker/smiley icon, field, blue paper-plane send. End: smiley, "Message", paperclip, mic.
- iOS attachment sheet: full-width card with header "Cancel / title / magnifier", content, and a bottom tab bar of 4 grey glyph tabs (selected tab blue).
- Android attachment sheet: white card with drag handle, content, and a bottom row of 5 coloured circular buttons (Gallery blue, File light-blue, Location green, Poll yellow, Music red). The selected button gets a ring.
- Gallery grid, iOS (3 columns): camera-preview cell, 2 rows tall (room with yellow armchair, camera glyph top-right), Christ the Redeemer on Corcovado at sunset (video 0:09), donuts, piano hand, night sky with Joshua tree video 0:21, pink dahlia, ceramic vase, tree bark with green bokeh, beach cliffs, autumn forest road aerial, alpine river valley.
- Gallery grid, Android: camera cell, 1 cell (room with yellow armchair, white camera icon centred), Christ the Redeemer / Corcovado sunset, donuts, dahlia, vase, tree bark, beach stairs, autumn road aerial, alpine lake, dark office ceiling, coffee cup, palm trees. Every cell has a selection circle.

## 5. Assets
| type | description | animated | where used | platform | source |
|---|---|---|---|---|---|
| wallpaper | Default Telegram light wallpaper: blue (left) → teal → green → yellow-green (bottom right) gradient with the "math" doodle pattern (formulas, cube, triangles) | no (static in the clip) | Chat background | both | Telegram bundled |
| sticker | Duck in a pink→purple cap with a white star. The animation zooms out to reveal the duck in the cab of a pink/blue crane lowering a light-blue file labelled "4 GB", with yellow sparkle stars. About 30 fps; holds the close-up pose at the start | yes | Above the video at the start and end | both | Custom promo sticker (TGS/Lottie needed). Not a standard set as far as the frames show. **File required** |
| video | Drone footage of the Statue of Liberty (arm and torch, green copper) against the Lower Manhattan skyline, One WTC, water. Slow orbit/pan. Must loop seamlessly over 6.5 s, or be seeked so frame 389→0 continues. Shown as a 4 GB file being downloaded/streamed | yes | Alicia's video message | both | Custom content. **File required** (H.264 MP4, about 16:10 or similar; the bubble shows about 1.6:1) |
| photo (reply thumb) | Small thumbnail of the same NYC video | no | Arthur's reply quote | both | Derived from the video |
| sticker | Blue cartoon whale, white belly, big open smile. Waves its fin, water spout, sparkles | yes | Incoming sticker between Arthur and Mario | both | Telegram animated sticker (set name not determined). **TGS file required** |
| custom emoji | 🎉 party popper, animated (confetti) | yes | End of the draft and of the outgoing caption | both | Animated emoji (Telegram animated-emoji / custom-emoji pack). **TGS required** |
| custom emoji | 🤩 star-struck face, animated (star eyes, mouth opens) | yes | Mario's "Big city, bigger files" | both | Animated emoji. **TGS required** |
| avatar | Alicia: young woman with teal/turquoise hair and dark sunglasses, teal background | no | Beside the video message | both | Custom photo. **File required** |
| avatar | Arthur: bearded man with a cap, neon purple/blue background | no | Beside Arthur's reply | both | Custom photo. **File required** |
| avatar | Mario: smiling curly-haired man in an orange top, warm sunlight | no | Beside Mario's reply | both | Custom photo. **File required** |
| photo ×10 + camera cell (iOS) / ×11 + camera cell (Android) | Gallery contents listed in §4 (2 of the iOS cells are videos: 0:09 Corcovado sunset and 0:21 Joshua-tree night sky; the camera cell needs a static room-with-yellow-armchair image) | camera cell live | Attachment sheet Gallery | both | Custom device media library. **Files required** |
| icon | File-type icons: iOS orange "zip", blue "doc", green "apk" document glyphs. Android coloured circles with a document glyph (yellow, blue, green) | no | File tab list | both | Telegram bundled |
| icon | Attachment glyphs (Gallery, File, Location, Contact / Poll / Music), Internal Storage, Telegram folder and Gallery folder icons, iCloud and gallery row icons | no | Sheet | both | Telegram bundled |
| icon | Green circular "file" badge in the outgoing bubble | no | Outgoing bubble | both | Telegram bundled |
| effect | "4 GB" emphasis: pill zoom (f6–72) and file-size pulse with purple gradient (f215–263). Not app UI | yes | Pill, Presets.zip row | both | Custom post-production or demo-mode overlay. Must be rebuilt |

## 6. Loop
- Seam: iOS 2.57, Android 2.35. Not ≤0.5, but the change from last to first frame is one step of ongoing motion, not a cut: frame 0 adds the last character (🎉) to the draft, the playback time goes 0:04→0:05, and the video, sticker and progress ring advance one frame. Visually it loops cleanly.
- What differs between 389 and 0: the 🎉 in the composer (absent at 389), timer "0:04"→"0:05", ring angle, video frame and sticker frame.
- Start state the remake must return to: chat scrolled up so the duck sticker (start pose) and Alicia's video fill the view; progress "0:05 / 1,4 GB / 4 GB"; draft fully typed with 🎉; send button visible; no attachment sheet. The later messages (Arthur, whale, Mario) already exist below the fold. The original's send transition scrolls down to them, so they are history, not new arrivals.
- How the original returns: after the send, the chat is scrolled back up and the draft is retyped in about 25 frames with ease-out, while the download counter is reset to 1,3–1,4 GB. In the real app this means:
  1. The sent Presets.zip message must be removed (or the scenario reset) while it is off-screen below the fold, during the scroll-up.
  2. The draft must be restored by scripted fast typing ending with 🎉 at the loop point.
  3. The fake download progress and playback time must be reset to 1,3 GB / 0:04 (the video is still "downloading" at the end: 3,8 GB at f280).
  4. The video must be looped or seeked so its frame at 389→0 is continuous.
  5. The duck sticker must restart so its close-up pose is held at f374–389 and the zoom-out starts at about f6.
  6. The whale sticker and emoji can be in any phase at the end because they are off-screen at the loop point.
- Alternative design: start and end on the identical start state, and do the scroll-back and retype as a deterministic scripted reverse. Frame 0 must equal frame 390 (one frame after the last) for a perfect seam, so record one extra frame and trim it.

## 7. iOS vs Android
- Pixel size and scale: iOS 1170×1754 (390 pt @3x); Android 720×1074 (360 dp @2x).
- Timing: identical frame-for-frame (same motion profile, same onsets).
- Bottom chrome: iOS shows the home indicator. Android shows the 3-button nav bar (‖‖‖ ○ ‹).
- Composer at start: iOS has the paperclip at left and a round ↑ send. Android has a smiley at left, **no paperclip visible** and a paper-plane send. End: iOS paperclip | Message (sticker icon) | mic; Android smiley | Message | paperclip | mic.
- Attachment sheet: iOS has a "Cancel / Gallery|File / 🔍" header and a 4-tab bar (Gallery, File, Location, Contact). Android has a drag handle, no header, and 5 coloured circular buttons (Gallery, File, Location, Poll, Mu…).
- Gallery contents differ (§4). iOS shows video duration badges; Android shows none.
- File tab: iOS has "Select from Gallery", "Select from iCloud", "RECENTLY SENT FILES" and 5 files incl. Telegram.apk 64,4 MB and DataClustering.zip 515 MB. Android has Internal Storage, Telegram and Gallery rows plus "Recently sent files", with 3 files visible plus Telegram.apk cut.
- Selection animation: iOS morphs the orange "zip" icon into a round badge (f272). Android turns the yellow file circle green and shifts the row (f272–273). On both the sheet already starts sliding down at f271, and the row is lifted with a green round file icon at f273.
- Content strings, names, avatars, stickers, emoji, wallpaper and the custom "4 GB" effects are identical.

## 8. Old-design elements
- iOS composer: flat light-grey panel with a rounded white field, standalone paperclip and blue ↑ circle. The current iOS app (telegram-ios-master) likely uses the new glass-style input panel and buttons (exact look unknown; verify in the build).
- iOS attachment sheet: opaque header with text "Cancel" and a magnifier, and a classic 4-tab glyph tab bar with text labels. The current design probably uses glass header buttons and a floating/glass tab bar (unknown; verify). Tab set and order may differ (Poll, Checklist, Music, etc.).
- iOS file-type icons ("zip"/"doc"/"apk" coloured document shapes) and the "Select from Gallery/iCloud" inset grouped list: may be restyled (unknown).
- Android composer and attach sheet: 2022-era Material-like circular coloured attach buttons and white sheet. Current tmessages-beta-private may use a different attach-menu style or extra buttons (Checklist, Music fully visible, etc.). Also needs checking whether the attach button is visible while text is typed.
- Bubbles: classic bubble tails, sender-name colours, reply-quote style (vertical bar plus thumbnail). Current apps use the newer quote/reply block with a coloured background tint, possibly different corner radii and fonts (verify).
- Download pill: old layout with ring, stop square, "0:05" over "1,4 GB / 4 GB". The current media-download overlay may differ.
- Wallpaper: same default gradient/pattern family. The current default colours or pattern may differ.
- Frame widths: 390 pt (iOS) and 360 dp (Android). The new spec requires 402 pt, so text wrapping and bubble widths will change.
- Android navigation: 3-button bar shown. The current target (Pixel emulator per skill) may use gesture navigation (decide per spec).

## 9. Demo-mode requirements
Seed offline:
- Account: Telegram Premium active, so a 4 GB upload is allowed and no limit sheet appears.
- Group chat containing Alicia, Arthur and Mario, each with an avatar photo. History, oldest to newest:
  1. Duck "4 GB" crane sticker (sender unknown; suggest Alicia, grouped before her video).
  2. Alicia: video "Went to NYC and got plenty of stock footage" (NYC video, size 4 GB, shown downloading/streaming).
  3. Arthur: reply to Alicia's video, "4 GB?".
  4. Whale sticker (from Mario, grouped with his next message; the avatar is shown only on Mario's reply).
  5. Mario: reply to Arthur, "Big city, bigger files 🤩" (animated custom emoji).
- All timestamps 9:41.
- Draft in the composer: "Here’s 4 GB of editing presets,⏎should make things easier⏎for your next video 🎉" with animated 🎉.
- Fake download state for the video: progress from 1,3/1,4 GB at the start to 3,8 GB at about f280 (+0.1 GB per ~12 frames), a never-completing download, autoplay streaming with playback time 0:04–0:09, and the stop-square ring.
- "Recently sent files" list: Presets.zip 4 GB, Budget2022.doc 15 KB, Contest.zip 63 MB, Telegram.apk 64,4 MB, DataClustering.zip 515 MB. Sizes must be faked (no real 4 GB file).
- Device media library: gallery photos and videos (§4). Camera preview cell: a static image of a room with a yellow armchair, or the simulator/emulator camera feed replaced.
- Sending must work offline. The message appears immediately as read (✓✓, 9:41), with no clock or progress icon on the 4 GB file and no upload progress.

Scripted interactions (60 fps, frame numbers as in the original; the remake must show tap indicators):
- f6–72: pill zoom emphasis (custom overlay).
- About f120: tap the attach button. Sheet opens f124–149.
- About f177: tap the "File" tab. Page switch f180–209.
- f215–263: "4 GB" size pulse (custom overlay).
- About f268: tap the Presets.zip row. Selection f270–275 with the sheet dismissal starting at f271, send transition f276–304. Draft becomes the caption, chat scrolls to the bottom, composer empties.
- f305–359: hold.
- f360–389: programmatic scroll back to the start position, removal of the sent message off-screen, fast typing of the draft (per-frame schedule in §3 #15), 🎉 inserted at the loop frame.
- Android: the attach button is not visible while text is in the composer in the original. The remake must check whether the current app shows it, or open the sheet another way.

## 10. Localization
UI strings (from the language pack):
- iOS: Cancel; Gallery; File; Location; Contact; Select from Gallery; Select from iCloud; RECENTLY SENT FILES; Message (placeholder).
- Android: Gallery; File; Location; Poll; Music; Internal Storage; Browse your file system; Telegram; Browse the app's folder; Gallery; To send images without compression; Recently sent files; Message.
- Number and unit formatting: GB / MB / KB and the decimal separator. The original English clip shows a comma ("1,4 GB", "64,4 MB"), which is probably a device-locale artefact. The remake should use locale formatting (en: "1.4 GB").

Content strings (one translation per language):
- Names: Alicia, Arthur, Mario.
- "Went to NYC and got plenty of stock footage" (and its truncated quote "Went to NYC…").
- "4 GB?"
- "Big city, bigger files" (+🤩).
- "Here’s 4 GB of editing presets, should make things easier for your next video" (+🎉). Three lines with explicit breaks: re-break per language so it fits in 3 lines at 402 pt.
- File names: Presets.zip, Budget2022.doc, Contest.zip, Telegram.apk, DataClustering.zip. Could stay as-is or be localised ("Presets" → local word).
- The "4 GB" inside the duck sticker is baked into the sticker artwork. Localised units (e.g. "4 ГБ") would need sticker variants.

Timing-sensitive strings:
- The draft is retyped in f362–389 (about 80 chars in 25 frames with ease-out). Longer translations need a faster or longer typing schedule, and the composer height (3 lines) must match the start state.
- Caption length changes the outgoing bubble height and therefore the final scroll position.
- "Big city, bigger files" and "Went to NYC…" wrapping affect the layout.
- The "4 GB" emphasis overlays must be positioned per language (label width and position change).

## 11. Verification
Checked independently against the frames, motion.csv, seam.txt and ffprobe of both originals.

What was checked:
- ffprobe: iOS 1170×1754, Android 720×1074, both 60/1 fps, 390 frames, 6.500 s. Matches §2.
- seam.txt: iOS 2.57236, Android 2.35172. Matches §2/§6. first.png vs last.png: the only visible differences are the 🎉 in the draft (absent at f389) and the pill time 0:04→0:05, as claimed.
- Motion onsets (value >0.3 after ≥10 frames ≤0.3, frame = round(pts×60)): iOS f168 (0.81), f180 (1.08), f252 (0.32), f264 (0.49); Android f180 (0.98), f264 (0.43). All are explained within ±6 frames: f168 = gallery blip (row 7), f180 = File tab switch (row 8), f252 = start of the "4 GB" shrink (row 10), f264 = colour snap-back of the label (rows 10/11). The other beats (f6 pill zoom, f125 sheet, f271 sheet dismissal, f362 rewind) start during continuous sticker/video motion, so the rule cannot flag them, but motion.csv shows them clearly (f125 7.6, f271 5.1, f361 5.4). No row lacks motion except the intended holds (rows 9 and 11, motion ≈0.0–0.1).
- Strings: compared on iOS f0, f150, f192–264, f270, f288–372, f384, f389 and Android f0, f132–180, f192–264, f270, f288–372, f389. All strings in §4 are verbatim correct (names, captions, draft with typographic apostrophe and 3 line breaks, "9:41", "1,4 GB / 4 GB", file names and sizes incl. "64,4 MB", iOS "Cancel / Gallery / File / Location / Contact / Select from Gallery / Select from iCloud / RECENTLY SENT FILES", Android "Internal Storage / Browse your file system / Telegram / Browse the app's folder / Gallery / To send images without compression / Recently sent files / Gallery · File · Location · Poll · Mu…", "Message"). Per-frame typing schedule spot-checked at f372 ("fo") and f384 ("vide").
- Region / status bar / theme: bottom region, no status bar, light theme with the default gradient "math" wallpaper, iOS home indicator, Android 3-button nav bar. Confirmed.
- iOS vs Android differences (§7): composer icons (iOS paperclip + round send; Android sticker icon, no paperclip, paper-plane), sheet header vs drag handle, 4 tabs vs 5 coloured buttons, File-tab rows and the number of visible files, gallery contents. All confirmed.

What was wrong and corrected:
- iOS row 6: the sheet does not settle at y≈128 px; it is at y≈400 px at f132 and expands to full height (header at y≈0) by about f146–150.
- iOS row 7: blips are at f156 and f168 (not f155/f167/f179); f180 is the tab-switch onset. Android row 7: the blip is at f156; there is no f168 blip on Android.
- Row 10: the "4 GB" shrink starts at f252 and the label is still slightly enlarged at f264 (grey), normal by about f266–270 (not "back to normal at f264").
- Rows 12/13 (both platforms): the sheet already starts sliding down at f271, overlapping the selection, not at f276. iOS sheet top at f276 is y≈580 px (not ≈730); Android y≈350 px of 1074. Android selection turns the yellow file circle green and the attach-button labels fade at f273.
- Gallery assets: iOS shows 10 photos + a 2-row-tall camera cell, Android 11 photos + a 1-cell camera cell (not 12/13 photos). Cell 2 is Christ the Redeemer on Corcovado at sunset, not a generic mountain.
- Android send icon at the start is a light-blue paper plane without a circle.
- §3 header: the claim "every onset falls on the same frame on both platforms" was refined (the iOS-only f168 blip).

No omitted assets were found beyond the gallery details above: the three avatars, duck and whale stickers, 🎉/🤩 custom emoji, NYC video and its reply thumbnail, wallpaper, file-type and attach icons are all listed.


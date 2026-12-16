# profile_badge — storyboard

Sources: `premium_promo_videos/ios/profile_badge.mp4`, `premium_promo_videos/android/profile_badge.mp4`. All frame numbers are source frame indices (60 fps). Pixel positions refer to each platform's own source frame (iOS 1170 px wide, Android 720 px wide).

**Lyric policy.** The chat and the chat list contain lines of a well-known song (rights-encumbered text). This storyboard does not transcribe them anywhere. They are referred to as follows:
- **lyric bubble 1** = the **voice transcription (lyric)**: the expanded transcription text inside the incoming voice message (48 characters, 2 lines on both platforms);
- **lyric bubble 2** = the incoming text message under the sticker (41 characters, 2 lines);
- **lyric bubble 3** = the outgoing text message at the bottom (45 characters, 2 lines, ends with an ellipsis);
- **lyric preview 4** = the message line of the Digital Nomads row in the chat list (40 characters). It does not repeat a chat bubble, but it is a further line in the same song-lyric style, so it is treated as a lyric.

The chat list rows of Alicia Torreaux and Premium User repeat the lines of lyric bubble 2 and lyric bubble 3. Every lyric slot can be seen in frame 0 (chat) and in frame 120 (iOS) / frame 150 (Android) (chat list). §9 and §10 give original replacement texts for the remake.

## 1. Summary

The clip demonstrates the **Premium badge after a user's name** (the star that marks a Premium user wherever their name appears). It opens in a one-on-one chat with **Premium User**, a Premium contact who is online and has a video avatar of a woman blowing a kiss. The chat uses a purple chat theme with a purple→pink→peach doodle wallpaper. It contains, from top to bottom: an incoming 0:12 voice message with its transcription expanded (lyric bubble 1), an outgoing animated Utya duck sticker, an incoming text message (lyric bubble 2) and an outgoing text message (lyric bubble 3).

First, the purple star after the name in the header pops, detaches and turns into a large glossy **3D Premium star** (a post-production overlay) while the chat pops back to the chat list. The star spins, flies down to the "Premium User" row, shrinks and becomes the row's blue star badge. After a short hold on the chat list the row is touched (grey highlight on iOS, ripple on Android). The badge pops and flies back up as a 3D star while the chat is pushed again, and it settles into the header as the purple badge. The duck sticker plays (blows a kiss, a heart floats, winks), and the clip ends on its opening frame.

The viewer should notice three things:
- the star badge appears next to a Premium user's name both in the chat header and in the chat list;
- it is the same badge in both places (the flight connects them);
- it takes each screen's accent colour (purple in the themed chat, blue in the list).

Corrections to the brief:
- The name itself is not coloured: it is black on iOS and white on Android. The purple comes from the chat theme (star, "online", back button, ticks).
- The move to the chat list is a plain back navigation. There is no visible finger, swipe, back-button highlight or tap indicator.
- The duck sticker is an **outgoing** message (right-aligned, sent by the viewer). It shows one heart (a blown kiss), not a reaction.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1170 × 1754 |
| duration | 5.000 s |
| frame count | 300 (0–299) |
| fps | 60 (60/1, constant) |
| codec | H.264 Main@4.0, yuv420p, bt709 tv range, no audio, 1 180 133 bytes |
| region | TOP of the screen. Visible from top to bottom: status bar, nav bar, content. The frame is the top 584.7 pt of a 390 × 844 pt notched iPhone at 3 px/pt. Confirms the placement fact. |
| status bar | visible on every frame. Bold "9:41" in the left ear (x ≈ 145–245, y ≈ 60–98); cellular 4 bars, Wi‑Fi and a full black battery in the right ear. No carrier, no Dynamic Island drawn, dark glyphs. Its background follows the screen: lilac-grey #EDE8E9 in the chat, light grey #F7F7F7 in the chat list, darker during the transitions (dim of the screen underneath, up to −23 levels at f43). |
| theme | light (day). Chat: a per-chat purple theme (accent ≈ #8B64D2) with a gradient doodle wallpaper. Chat list: the default blue day theme (accent #007AFF). |
| seam (first vs last) | 1.64113 |
| loop clean | no (> 0.5). The layout is identical. The differences are the pulse phase of the sticker's heart, the phase of the video avatar and a +1 global luma level (§6). |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 |
| duration | 4.983 s |
| frame count | 299 (0–298) |
| fps | 60 (60/1, constant) |
| codec | H.264 Main@4.0, yuv420p, bt709 tv range, no audio, 656 483 bytes |
| region | TOP of the screen. The frame starts with the status-bar strip and the header (chat toolbar or chat-list action bar), then content. Confirms the top placement. |
| status bar | NOT visible. Rows 0–59 are a perfectly flat fill (standard deviation 0) in the header colour, purple #8D73AB in the chat and blue #517DA3 in the list, with no clock and no icons. The status bar was blanked in the original. |
| theme | light. Chat: a purple chat theme (toolbar #8D73AB, play button #B48AFD, pink ticks #E1538F) with the same wallpaper as iOS. Chat list: the default blue theme (action bar #517DA3, list badge blue). |
| seam (first vs last) | 2.96561 |
| loop clean | no. The sticker shows its first frame (no heart) at f0 and its last frame (with heart) at f298. f0 is also ≈ 1.3 levels darker than every other frame (§6). |

## 3. Timeline

Motion values come from motion.csv (iOS 299 lines, Android 298 lines). Line i (0-based, pts (i+1)/60) is the difference between frame i and frame i+1, i.e. the change that first becomes visible in frame **i+1** (checked by decoding frames with ffmpeg). Motion values are quoted by line index; frame numbers in the event column are the frames where the change is visible. "Region" values (nav region, star region, …) are mean absolute luma differences that were measured on the decoded frames for the named crop.

Two things run under the whole clip and are not repeated in every row:
- The Premium User **video avatar** (in the chat header and in the list row) changes every second frame (30 fps content).
- The original has **encoder luma flicker**: whole-frame 1-level toggles. On iOS these are lines 10, 15–16, 24, 113–114, 196–197, 205–214, 239–240, 253–254, 260–261, 265–266 and 272–273; on Android lines 138–139, 174–177 and 187–188. The status-bar band, whose content is static, changes by exactly 1 level on these lines, so this is not content.

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 29 | 30 f / 0.500 s | Start state, the chat with Premium User. Header: purple "<" with the purple counter "2", "Premium User" (black) followed by the purple Premium star, "online" (purple) and the round video avatar on the right. Content: "Today" pill; incoming voice message 0:12 with its transcription expanded (voice transcription (lyric) = lyric bubble 1, see frame 0), 9:40; outgoing Utya duck sticker in its end pose (neutral face, red heart at its upper left, no time label); incoming lyric bubble 2 (song lyric, see frame 0), 9:40; outgoing lyric bubble 3 (song lyric, see frame 0), 9:40 ✓✓. Motion lines 0–28 are ≤ 0.2 apart from the flicker lines 10, 15–16 and 24. | no | header video avatar; the sticker's heart pulses slightly (scale ≈ ±5 %, bbox x 603–735, y 799–903) |
| 2 | 30 | 0.500 | 31 | 2 f / 0.033 s | Star launch. f30: the star after the title pops from ≈ 44 to ≈ 54 px (line 29 = 0.15; nav region 0.76). f31: it has left the title and sits ≈ 55 px lower at ≈ (750, 240), still flat purple (line 30 = 0.36; nav region 3.41). From f31 the title shows no star. | no | title star (from now on the overlay) |
| 3 | 32 | 0.533 | 66 | 35 f / 0.583 s | Back (pop) to the chat list. The chat, with its own nav bar and avatar, slides right off-screen. The chat list, with its own nav bar ("Edit", "Chats", compose), search bar and folder tabs, slides in from the left with parallax: it starts ≈ 1/3 of the width to the left, dimmed, and brightens as it arrives. The status-bar glyphs stay; their background changes from lilac-grey to light grey. First moved frame f32 (line 31 = 10.45), peak line 36 (15.86, visible in f37). The chat's last sliver leaves in f66 (line 65 = 1.28, line 66 = 0.18). **Flying star** (post-production overlay, keyframes in §3.1): it grows into a glossy 3D star with a magenta → violet → blue gradient and a sparkle texture, Ø ≈ 500 px at f42–44, spins about its vertical axis (edge-on at ≈ f36 and ≈ f48–50), and travels down-left from the header to the "Premium User" row, shrinking to ≈ 115 px by f66. The real list badge is hidden during the flight. | no | both screens (slide, parallax, dim), status-bar background, flying star (path, scale, spin, colour) |
| 4 | 67 | 1.117 | 104 | 38 f / 0.633 s | Star lands on the list badge at (594, 1091). f66–72: still the small gradient star, slightly above the final spot; f75: blue-violet; f78: flat blue but ≈ 1.5× the badge; then it shrinks to the 44 px blue badge, settled by ≈ f104 (star region 9.7 at line 67 → 0.22 at line 104 → 0.06 at line 112). | no | star → badge; list-row video avatar |
| 5 | 105 | 1.750 | 146 | 42 f / 0.700 s | Static chat-list hold: Saved Messages (pinned), Alicia Torreaux, Premium User ★, Digital Nomads, Alexis Cantrell (strings in §4). Only the Premium User row's video avatar moves; lines 113–114 (0.77 / 0.73) are flicker. | no | list-row video avatar |
| 6 | 147 | 2.450 | 149 | 3 f / 0.050 s | Touch-down on the "Premium User" row: the row turns grey (selection highlight, partial in f147, full in f148; line 146 = 0.30, line 147 = 0.66). No ring, no cursor. | no (app row highlight only) | row highlight |
| 7 | 150 | 2.500 | 153 | 4 f / 0.067 s | Star launch from the row. f150: the blue badge pops to ≈ 54 px with a slight tilt (line 149 = 0.43; star region 14.0). f151: it rises out of the row to the upper right. f152: ≈ (632, 990), 64 px. f153: ≈ (622, 926), 156 px, blue gradient. From f152 the row shows no badge. | no | flying star |
| 8 | 154 | 2.567 | 189 | 36 f / 0.600 s | Push into the chat. The chat slides in from the right over the list, which moves ≈ 1/3 to the left and dims. The slide is first visible in f154 (line 153 = 10.53), peaks at line 157 (18.29, visible in f158) and last changes in f189 (line 188 = 0.87, line 189 = 0.31). Flying star: rises over Alicia's row and Saved Messages, Ø ≈ 350–420 px at f158–162; turns from a blue gradient to violet/magenta as it reaches the chat; edge-on at ≈ f166 and again at ≈ f182–186 next to the title; arrives at the title badge spot at ≈ f188–190, ≈ 65–70 px, ≈ 16 px too low. The duck sticker restarts from its first frame when the chat appears (≈ f150–154); it is already in the kiss pose when it enters the frame at f168. | no | both screens, status-bar background, flying star, sticker |
| 9 | 190 | 3.167 | 234 | 45 f / 0.750 s | Star lands in the header: it shrinks to the 44 px badge, turns from the gradient to flat purple and rises ≈ 16 px into place. Settled by ≈ f220–234 (title-star region 4.6 at line 189 → < 0.11 from line 234). | no | star → badge; sticker; header video avatar |
| 10 | 235 | 3.917 | 289 | 55 f / 0.917 s | Chat hold while the sticker finishes (§3.2): neutral pose with the heart until f256, wink f262–286, back in the end pose at f290 (line 288 = 0.21, line 289 = 0.09). | no | sticker; header video avatar |
| 11 | 290 | 4.833 | 299 | 10 f / 0.167 s | End hold = start state: same layout, same sticker pose. The differences from f0 are the heart's pulse phase, the video avatar's phase and a +1 global luma level (§6). Lines 290–298 = 0.02–0.05. | no | heart pulse; header video avatar |

### Android
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 88 | 89 f / 1.483 s | Start state, the chat with Premium User. Header: purple toolbar (#8D73AB; the flat status-bar strip above it has the same colour) with ←, the round video avatar, "Premium User" (white) followed by a pale lavender Premium star, "online", a phone icon and ⋮. Content as on iOS with 10:30 times: "Today"; incoming voice 0:12 with the expanded voice transcription (lyric) = lyric bubble 1 (see frame 0), 10:30; outgoing duck sticker; incoming lyric bubble 2 (song lyric, see frame 0), 10:30; outgoing lyric bubble 3 (song lyric, see frame 0), 10:30 ✓✓ (pink ticks). Unlike iOS, the sticker PLAYS here from its first frame (phases in §3.2): neutral without the heart (f0–4) → kiss (f12–36) → blown heart floats up-left (f44–70) → neutral with the heart (f82–88). f0 is an outlier frame, ≈ 1.3 levels darker over the whole chat area (line 0 = 1.28). f59 repeats f58 (line 58 = 0.01; only 498 px differ by more than 4 levels), a one-frame hitch of the sticker in the original recording. | no | sticker (60 fps); header video avatar |
| 2 | 89 | 1.483 | 89 | 1 f / 0.017 s | Star launch: the star after the title pops from ≈ 30 to ≈ 36 px (line 88 = 0.34; toolbar region 0.48). | no | title star |
| 3 | 90 | 1.500 | 124 | 35 f / 0.583 s | Back to the chat list. The chat slides right. The chat list (blue action bar #517DA3 with ☰, "Telegram", a search icon and the folder tabs) slides in from the left with parallax and dim; the flat top strip changes from purple to blue with its screen. First moved frame f90 (line 89 = 9.44), peak line 95 (14.46, visible in f96), last change in f124 (line 123 = 1.24, line 124 = 0.14). Flying star (§3.1): ≈ (445, 113) at f90, ≈ (426, 206) at f94, edge-on at ≈ f96, Ø ≈ 290–310 px at f100–104, edge-on again at ≈ f108–112, ≈ (350, 513) at f116, ≈ (357, 545) and ≈ 78 px at f124. The list badge is hidden during the flight. | no | both screens, top-strip colour, flying star |
| 4 | 125 | 2.083 | 171 | 47 f / 0.783 s | Star lands on the list badge at (360, 556): gradient at f124–130, violet at f130–132, flat blue from ≈ f134–138 at ≈ 1.5× size, shrinking to the 34 px badge by ≈ f164–171 (star region 8.4 at line 124 → 0.19 at line 164 → 0.02 at line 172). | no | star → badge; list-row video avatar |
| 5 | 172 | 2.867 | 193 | 22 f / 0.367 s | Static chat-list hold: Saved Messages, Alicia Torreaux, Premium User ★, Digital Nomads, Alexis Cantrell, Max Callan. Lines 174–177 and 187–188 are flicker. | no | list-row video avatar |
| 6 | 194 | 3.233 | 203 | 10 f / 0.167 s | Touch on the "Premium User" row: the Android ripple grows from ≈ (362, 580), just under the star badge, with a radius of ≈ 30 → 190 px over f194–198; the whole row is light grey at f200–203 (lines 193–202 = 0.05–0.31). No ring, no cursor. | no (app ripple only) | ripple, row highlight |
| 7 | 204 | 3.400 | 240 | 37 f / 0.617 s | Star launch and push. f204: the badge pops and the list begins to slide (line 203 = 2.68; star region 14.3). f205: the star rises out of the row (line 204 = 9.29). The chat slides in from the right over the list, and the header colour goes from blue to purple. Peak line 210 (16.50, visible in f211); last change in f240 (line 239 = 0.59, line 240 = 0.31). Flying star (§3.1): blue gradient at ≈ (389, 383) at f210, Ø ≈ 300 px at f212–214, ≈ (398, 257) at f216, ≈ (409, 204) at f220, edge-on at ≈ (416, 187) at f222, violet/magenta from ≈ f228 as it nears the title, below the title spot at f236–240 and edge-on again at f240–246. | no | both screens, header colour, flying star |
| 8 | 241 | 4.017 | 291 | 51 f / 0.850 s | Star lands in the header: a pinkish-lavender star ≈ 1.5× the badge at f248–256 shrinks to the pale lavender badge at (452, 86), settled by ≈ f280–286 (title-star region < 0.1 from line ≈ 280). The sticker does NOT restart: it continues with the wink (f240–268), is back in the end pose at f270, and the heart pulses slightly until ≈ f291. | no | star → badge; sticker; header video avatar |
| 9 | 292 | 4.867 | 298 | 7 f / 0.117 s | End hold. The layout is identical to f0, but the sticker is in its END pose (with the heart) while f0 shows its FIRST frame (no heart), so the loop jumps visibly (§6). Lines 291–297 = 0.01–0.03. | no | header video avatar |

### 3.1 Flying star keyframes

Approximate star centres in source pixels (± 10–20 px), measured with a saturated-colour component tracker plus manual reading of the frames. The size is the bounding-box width; "edge-on" means the star is seen from the side while spinning.

| flight | frames → (x, y), size |
|---|---|
| iOS back (title → row) | f30 (764, 187) 54 px pop · f31 (750, 240) ≈ 48 · f34 (740, 426) ≈ 185 · f36 (718, 550) edge-on · f40 (642, 688) ≈ 430 · f42 (660, 776) ≈ 500 (largest) · f44 (674, 830) ≈ 490 · f48–50 (≈ 630, 920) edge-on · f56 (580, 1002) ≈ 175 · f66 (590, 1070) ≈ 115 · f70 (592, 1074) ≈ 95 · f104 (594, 1091) 44 = badge |
| iOS push (row → title) | f150 (594, 1091) 54 pop · f152 (632, 990) 64 · f155 (628, 822) ≈ 240 · f158 (642, 676) ≈ 320 · f162 (720, 524) ≈ 350–420 (largest) · f166 (720, 428) edge-on · f168 (742, 378) ≈ 110 · f174 (752, 288) ≈ 160 · f176–182 (≈ 750, 215) ≈ 70–90 · f184–186 (≈ 760, 207) edge-on · f190 (766, 203) ≈ 65 · f220–234 (764, 187) 44 = badge |
| Android back (title → row) | f89 (452, 86) 36 pop · f90 (445, 113) · f91 (437, 135) · f94 (426, 206) · f96 (396, 238) edge-on · f98 (≈ 360, 355) ≈ 130 · f100 (387, 384) ≈ 295 · f102 (402, 406) ≈ 310 (largest) · f108–112 (≈ 360, 480) edge-on · f116 (350, 513) ≈ 110 · f124 (357, 545) ≈ 78 · f164–171 (360, 556) 34 = badge |
| Android push (row → title) | f204 (360, 556) pop · f210 (389, 383) ≈ 185 · f212 (429, 322) ≈ 300 (largest) · f216 (398, 257) ≈ 240 · f220 (409, 204) ≈ 130 · f222 (416, 187) edge-on · f228–236 (≈ 442, 120 → 104) · f240–246 (≈ 445, 95) edge-on · f248 (451, 90) · f280–286 (452, 86) 30 = badge |

Colours of the 3D star, sampled at iOS f42 and f158:
- back flight: magenta #C260C3 / #BD5EBD (upper left), violet #9E60D7 (centre), blue-violet #7F68E9 / #6C7AED (right and bottom), with glitter specks;
- push flight: it starts blue (#4275FC, #3F87FB, #566BEA) and turns magenta-violet near the chat header.

Proportions are the same on both platforms: the largest star is ≈ 43 % of the frame width (iOS 500 / 1170, Android 310 / 720), about 11× (iOS) and 9× (Android) the badge.

### 3.2 Duck sticker phases

| pose | iOS frames | Android frames |
|---|---|---|
| neutral, no heart (the animation's first frames) | not visible (≈ f152–166, during the slide-in) | f0–4 |
| eyes squint | not visible | f8 |
| wing to the beak, eyes closed ("kiss") | f168–192 | f12–36 |
| wing stretched out, beak "o", small heart at the beak | f192–204 | f44–48 |
| heart grows and floats to the upper left | f208–228 | f52–70 |
| wing comes down, beak closes | ≈ f230 | f76 |
| neutral with the heart | f232–256 | f82–89, then again f224–238 after the push (the sticker was paused off-screen) |
| wink (right eye closed) | f262–286 | f240–268 |
| end pose (neutral with the heart; the heart pulses slightly) | f0–31 and f290–299 | f270–298 (static from ≈ f292) |

On iOS the whole animation runs from ≈ f152 to f290, ≈ 138 frames (≈ 2.3 s), at 60 fps (the sticker region changes on every frame).

## 4. Screens & UI

Two screens, in the order chat → chat list → chat, with a standard pop and push transition between them. There are no menus, sheets, keyboard or composer in the window. The input panel is not visible: in the original the last bubble ends ≈ 16 pt (iOS) / ≈ 14 dp (Android) above the bottom edge of the frame.

iOS chat, top to bottom: status bar → nav bar (purple "<" back chevron with the purple counter "2", centred "Premium User" + purple star, "online" under it, round avatar on the right) → wallpaper with the "Today" pill → incoming voice bubble (purple round play button, waveform, "0:12", collapse "^" button in a light lilac rounded square at the top right, lyric bubble 1 on 2 lines, time) → outgoing duck sticker (right side, heart at its upper left, no time capsule) → incoming white text bubble (lyric bubble 2) → outgoing lilac text bubble (lyric bubble 3, purple time and ✓✓).

iOS chat list: status bar → nav bar ("Edit" in blue, "Chats", blue compose icon) → grey search field "Search" → folder tabs (selected "All Chats" in blue with a blue underline, "Work", "Groups" with a blue counter "2", "Channels", "Bots") → rows 80 pt high: Saved Messages (pinned, grey background), Alicia Torreaux, Premium User (blue star, green online dot), Digital Nomads (muted, three lines), Alexis Cantrell. The bottom of the Alexis row is at the frame edge; no tab bar is visible.

Android chat: flat purple status-bar strip → purple toolbar (←, avatar, "Premium User" + pale star, "online", phone, ⋮) → the same content column as iOS (white incoming bubbles, pale pink outgoing bubble with pink ✓✓).

Android chat list: flat blue strip → blue action bar (☰, "Telegram", search icon) → folder tabs in the same blue bar ("All" selected in white with a white underline, "Work", "Groups", "Channels", "Bots"; no counters) → rows ≈ 70 dp high: Saved Messages (pinned, grey), Alicia Torreaux, Premium User, Digital Nomads, Alexis Cantrell, Max Callan.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (status bar) | status bar left | iOS |
| 2 | ui (unread counter) | purple pill right of the "<" back chevron, chat header | iOS |
| Premium User | content (name) | chat header title (followed by the star badge); chat list row 3 title (followed by the star badge) | iOS + Android |
| online | ui (presence) | chat header subtitle (iOS purple, Android pale lavender-white) | iOS + Android |
| Today | ui (date header) | pill above the first message | iOS + Android |
| 0:12 | content-derived (voice duration) | under the waveform of the voice message | iOS + Android |
| voice transcription (lyric) = lyric bubble 1 (song lyric, see frame 0) | content (lyric, not transcribed; 48 characters, 2 lines) | inside the voice bubble, under the waveform | iOS + Android |
| 9:40 | content-derived (message time) | voice bubble, incoming text bubble, outgoing text bubble (with ✓✓) | iOS |
| 10:30 | content-derived (message time) | the same three bubbles; also the times of Alicia Torreaux and Premium User in the list | Android |
| lyric bubble 2 (song lyric, see frame 0) | content (lyric, not transcribed; 41 characters, 2 lines) | incoming text bubble | iOS + Android |
| lyric bubble 3 (song lyric, see frame 0) | content (lyric, not transcribed; 45 characters, 2 lines, ends with an ellipsis) | outgoing text bubble | iOS + Android |
| Edit | ui | list nav bar, left, blue | iOS |
| Chats | ui (screen title) | list nav bar, centre | iOS |
| Search | ui (placeholder) | search field under the nav bar | iOS |
| Telegram | ui (screen title) | list action bar | Android |
| All Chats | ui (folder tab, selected) | tab 1, blue with underline | iOS |
| All | ui (folder tab, selected) | tab 1, white with underline | Android |
| Work | content (folder title) | tab 2 | iOS + Android |
| Groups | content (folder title) | tab 3 | iOS + Android |
| 2 | ui (folder unread counter) | blue pill after "Groups" | iOS |
| Channels | content (folder title) | tab 4 | iOS + Android |
| Bots | content (folder title) | tab 5 | iOS + Android |
| Saved Messages | ui (system chat name) | row 1 title (pinned) | iOS + Android |
| docs.pdf | content (file name) | row 1 preview, after a 📎 paperclip glyph | iOS + Android |
| Sun | ui (weekday, derived from the date) | row 1 date, above the pin icon | iOS + Android |
| Alicia Torreaux | content (name) | row 2 title | iOS + Android |
| 9:41 | content-derived (time) | row 2 time | iOS |
| Alicia preview = the line of lyric bubble 2 (song lyric, see frame 120 iOS / 150 Android) | content (lyric, not transcribed) | row 2 preview; iOS 2 lines, Android 1 line ellipsized | iOS + Android |
| 1 | ui (unread counter) | row 2 badge (iOS blue, Android green #43CF58) | iOS + Android |
| 9:40 | content-derived (time) | row 3 time, after the green ✓✓ | iOS |
| Premium User preview = the line of lyric bubble 3 (song lyric, see frame 120 iOS / 150 Android) | content (lyric, not transcribed) | row 3 preview; iOS 2 lines, Android 1 line ellipsized | iOS + Android |
| Digital Nomads | content (group name) | row 4 title, followed by a muted-speaker icon | iOS + Android |
| 8:59 | content-derived (time) | row 4 time | iOS + Android |
| Jennie | content (sender name) | row 4: on its own line in black (iOS); as the blue prefix "Jennie:" before the message (Android) | iOS + Android |
| lyric preview 4 (song lyric, see frame 120 iOS / 150 Android) | content (lyric, not transcribed; 40 characters) | row 4 message line; iOS full on one line, Android ellipsized | iOS + Android |
| 2 | ui (unread counter, muted) | row 4 badge, grey | iOS + Android |
| Alexis Cantrell | content (name) | row 5 title | iOS + Android |
| 😅 Sticker | ui (media label "Sticker") + emoji | row 5 preview | iOS |
| Amazing! | content (message) | row 5 preview | Android |
| Mon | ui (weekday) | row 5 date (iOS); row 6 date (Android) | iOS + Android |
| Tue | ui (weekday) | row 5 date | Android |
| Max Callan | content (name) | row 6 title | Android |
| But first, it’s time for a long lunch brake | content (message; sic "brake", typographic apostrophe) | row 6 preview | Android |

Non-text UI:
- iOS: back chevron and counter pill (purple); the Premium star badge (purple #8B64D2 in the chat header, blue #007AFF in the list, 44 px); round avatar; purple play button; waveform bars; collapse "^" button; date pill; bubble tails; ✓✓ (purple in the chat, green in the list); compose icon; magnifier; blue folder underline; pin icon; 📎 paperclip glyph; muted-speaker icon; green online dot on the list avatar; list separators; the grey row highlight on touch; status-bar glyphs.
- Android: ←; round avatar; star badge (pale lavender ≈ #D5C8EA in the chat header, blue ≈ #2E91F1 in the list, ≈ 34 px); phone icon; ⋮; light purple play button; waveform; "^"; ✓✓ (pink in the chat, green in the list); ☰; search icon; white tab underline; pin-in-a-circle icon; paperclip; muted-speaker icon; green online dot; unread pills (green, grey); the touch ripple.

Key positions in the source frames:
- iOS chat: title badge (764, 187); back "<" (45, 210); counter (112, 210); avatar centre (1097, 210), Ø ≈ 105. "Today" pill y 308–366; voice bubble x 48–908, y 396–738; duck x 705–1090, y 860–1280, with the heart at ≈ (670, 850); incoming bubble x 48–750, y 1346–1514; outgoing bubble x 393–1122, y 1544–1706.
- iOS list: search y 288–395; tabs ≈ y 440–551; rows at y 552 / 792 / 1032 / 1272 / 1512 (240 px pitch); list badge (594, 1091).
- Android chat: title badge (452, 86); ← (51, 103); avatar centre (156, 103), Ø ≈ 76. "Today" y 178–210; voice bubble x 12–510, y 232–432; duck x 432–665, y 525–783; incoming bubble y 826–927; outgoing bubble x 288–708, y 943–1045.
- Android list: tabs y ≈ 160–235; rows at y 237 / 370 / 510 / 650 / 790 / 928 (≈ 139 px pitch); list badge (360, 556); ripple origin (362, 580).

## 5. Assets

| type | description | animated? | where used | platform | origin |
|---|---|---|---|---|---|
| avatar (video) | Premium User: a young woman with long dark hair and a black top blowing a kiss to the camera, light room background | yes (a profile video playing at 30 fps; header and list both move) | chat header (iOS right, Android left of the title), list row 3 (with the green online dot) | both | custom content: a Premium profile video. Needs an MP4 and a first-frame JPEG. |
| avatar (photo) | Alicia Torreaux: a young woman with long wavy light-brown hair, hand at her cheek, light background | no | list row 2 | both | custom content |
| avatar (photo) | Digital Nomads: a brown French bulldog in a black hoodie in front of red/blue glitter bokeh | no | list row 4 | both | custom content (group photo) |
| avatar | Alexis Cantrell: the 🤩 star-struck face on a light-blue → blue gradient circle | no | list row 5 | both | custom content (emoji-on-gradient image, possibly an avatar-constructor photo) |
| avatar (photo) | Max Callan: a young man with dark hair and black-rimmed glasses, grey suit jacket over a patterned shirt, snowy forest | no | list row 6 | Android (iOS shows only 5 rows) | custom content |
| avatar (system) | Saved Messages bookmark (iOS cyan→blue gradient, Android flat light blue) | no | list row 1 | both | drawn by the app |
| sticker | Yellow Utya duck with an orange beak, glossy highlights and a wing in front of its chest. It squints, puts its wing to its beak (kiss), stretches the wing out with an "o" beak and a small red heart, the heart grows and floats to the upper left, then it returns to neutral, winks and ends neutral with the glossy red heart beside its head. Phases in §3.2. | yes (TGS/Lottie, 60 fps, ≈ 2.3 s) | outgoing sticker message in the chat (right side, no time capsule visible) | both | Telegram's **Utya** duck character, most likely the 😘 sticker of the official animated pack "Utya Duck" (`t.me/addstickers/UtyaDuck`); the exact document cannot be confirmed from the frames. The same animation could also be a single Utya custom emoji, but its size and the missing time capsule do not tell. Not bundled in either app: both only ship the `utyan_*` empty-state animations. **TGS file needed.** |
| voice message | 0:12 voice note: purple waveform (unplayed), the transcription expanded | no (static waveform) | incoming voice bubble | both | custom content. Only the duration and waveform are visible; no audio is heard. The transcription is lyric bubble 1 and must be replaced (§9). |
| wallpaper | Gradient: purple (#C284BB, top left) → pink → peach (#E0C3B0, top right), lighter pink at the bottom (#E1BDD3), with Telegram's "love" doodle pattern (teddy bear, doves, gift box with a bow, hearts, envelope, cupcake, rings, lips, cat, bunny, rainbow, heart-shaped sunglasses, a phone with hearts, "LOVE" lettering) | no (does not scroll) | chat background | both | Telegram built-in pattern with a per-chat theme gradient. It is the same wallpaper as the voice_to_text clip; the exact theme is unknown. |
| theme accent | iOS chat accent ≈ #8B64D2 (back, counter, star, "online", play, ticks); Android toolbar #8D73AB, play #B48AFD, ticks #E1538F | no | chat screen only (the list uses the default blue) | both | per-chat theme |
| icon (badge) | Premium star after the name. iOS: purple 44 px (chat), #007AFF 44 px (list). Android: pale lavender (chat), blue (list), ≈ 34 px | pop at launch; hidden during the flights | chat header, list row 3 | both | drawn by the app (the user is Premium and has no emoji status) |
| other (overlay) | Flying 3D star: glossy, extruded, rounded five-point star with a magenta → violet → blue gradient (blue-tinted on the push) and glitter specks; pops, grows to ≈ 43 % of the frame width, spins about its vertical axis, shrinks onto the target badge and recolours to it (§3.1) | yes | iOS f30–104 and f150–234; Android f89–171 and f204–286 | both | **post-production overlay** (not app UI). Its look matches Telegram's own Premium 3D star: iOS `submodules/PremiumUI/Resources/star2` (SceneKit scene loaded by `PremiumStarComponent`), Android `TMessagesProj/src/main/assets/models/star.binobj` (GL star). |
| file | "docs.pdf" (the last message of Saved Messages; only the preview is visible) | no | list row 1 | both | custom content |
| emoji | 😅 (Apple emoji glyph in "😅 Sticker") | no | list row 5 | iOS | system emoji (the preview of a sticker sent with 😅) |
| icon | iOS: back chevron, compose, magnifier, pin, paperclip, mute, ✓✓, online dot, status-bar glyphs. Android: ←, phone, ⋮, ☰, search, pin-in-a-circle, paperclip, mute, ✓✓, online dot | no | headers, rows | both | Telegram bundled / system |
| other (touch feedback) | iOS grey row highlight; Android ripple from the touch point | yes | list row 3 | both | drawn by the app |
| other (tap indicator) | none in either clip: no ring, no cursor | — | — | — | — |

There are no reactions, no stories or story rings, no keyboard and no composer in the window.

## 6. Loop

- The seam is 1.64113 on iOS and 2.96561 on Android (> 0.5 on both), so the loop is not clean. The layout of the start and end states is identical: outside the sticker and the avatar, the first and last frames differ only by encoder noise (iOS 451 px > 24 levels, scattered on text edges; Android 1 640 px, nearly all of them the left part of the heart).
- How the scenario returns to its start: chat → back → chat list → touch the row → push → chat. The push re-opens the same chat in the same layout, so frame 299/298 shows the same screen as frame 0.
- iOS seam breakdown:
  - a +1 global luma level at the end (status-bar band 228.46 vs 227.44 at f0). The original toggles between two levels (f0–10 low, mostly high from f170), which accounts for ≈ 1.0 of the 1.64;
  - the heart of the sticker's end pose pulses, and f0 and f299 are at different pulse phases (heart region mean 15.7, contributing ≈ 0.17);
  - the header video avatar is at a different phase (avatar region mean 4.7, contributing ≈ 0.04);
  - the rest is the duck body and noise.
- Android seam breakdown:
  - the sticker: f0 shows the animation's FIRST frame (neutral, no heart), f298 its LAST frame (heart beside the head). The sticker region mean is 8.6, contributing ≈ 1.2;
  - f0 is ≈ 1.3 levels darker than f1–f298 over the whole chat area, contributing most of the remaining ≈ 1.5;
  - the video avatar phase (avatar region mean 8.0, contributing ≈ 0.09).
- For the remake:
  - the end state must equal the start state exactly: the chat screen with the same scroll position and bottom inset (§9), the header badge settled, the sticker on the same frame at both ends (recommended: its last frame, held still, as on iOS), the avatar on the same frame (recommended: a static avatar), the status bar pinned, "online" not recomputed, and no highlight or ring left;
  - the push must re-open the chat at exactly the launch layout, and the star must have fully landed (badge at its final size and colour) at least 0.4 s before the end;
  - the sticker must be back on its held end frame at least 0.4 s before the end. The requirements ask for motion < 0.15 in the last 0.4 s, and in the original the wink still runs until f286, so the remake moves the row tap earlier (§9);
  - the back ring may start a few frames after f0 (its approach takes ≈ 0.4 s before the touch at f26), so the stillness across the seam comes from the end hold (≥ 0.4 s) plus f0–1.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| size / length | 1170 × 1754, 300 f (5.000 s) | 720 × 1074, 299 f (4.983 s) |
| beat timing | star pop f30, back f32–66, star landed ≈ f104, touch f147, star pop f150, push f154–189, star landed ≈ f234, sticker done f290, end hold f290–299 | star pop f89, back f90–124, landed ≈ f171, touch f194 (ripple), star pop + push f204–240, landed ≈ f286, end hold f292–298 |
| opening hold | 0.5 s, sticker static in its end pose | 1.5 s, sticker plays its first half (kiss, heart) |
| sticker after the push | restarts from frame 0 and plays the whole animation (f152–290) | resumes where it stopped (neutral → wink → end pose, f224–270); it is not restarted |
| status bar | visible: 9:41, signal, Wi‑Fi, battery | blank flat strip in the header colour |
| chat header | light lilac-grey bar; purple "<" + counter "2"; centred black title + purple star; purple "online"; avatar on the right | purple toolbar; ←; avatar left of a left-aligned white title + pale lavender star; "online"; phone; ⋮; no counter |
| chat-list header | "Edit" / "Chats" / compose, search field, folder tabs "All Chats · Work · Groups 2 · Channels · Bots" | blue action bar "☰ Telegram 🔍" with folder tabs "All · Work · Groups · Channels · Bots" (no counter) |
| message times | 9:40 (all three bubbles) | 10:30 |
| list times | Alicia 9:41, Premium User 9:40, Digital Nomads 8:59; Sun / Mon | Alicia and Premium User 10:30, Digital Nomads 8:59; Sun / Tue / Mon |
| list rows | 5 (Saved, Alicia, Premium User, Digital Nomads, Alexis) | 6 (+ Max Callan) |
| previews | wrap to 2 lines; Digital Nomads has 3 lines with "Jennie" on its own line | 1 line, ellipsized; "Jennie:" prefix in blue |
| Alexis Cantrell | "😅 Sticker", Mon | "Amazing!", Tue |
| unread badges | blue "1", grey "2" | green "1", grey "2" |
| pinned icon | plain pin | pin in a circle |
| touch feedback on the row | grey highlight from f147 | ripple from ≈ (362, 580) at f194–199, row grey at f200–203 |
| badge colours | chat purple #8B64D2, list #007AFF | chat pale lavender, list blue |
| outgoing ticks in the chat | purple | pink |
| flying star | largest ≈ 500 px (43 % of the width) | largest ≈ 310 px (43 %) |
| transition length | 35–36 f | 35–37 f |
| encoder artefacts | global ±1-level toggles | outlier dark f0, repeated frame f59, a few 1-level toggles |

## 8. Old-design elements

- **iOS chat-list header.** The clip has a flat bar with a text "Edit", a centred "Chats" and a compose glyph, a full-width "Search" field, and underlined text folder tabs headed "All Chats". The current iOS 13.2 (sample `pipeline/samples/ios-13.2-demo-boot-chatlist.png`) has a glass capsule "Edit", story avatars plus "Chats" plus the account's own Premium star in the title, a (+) story button, a round blue compose button, a capsule segmented folder control with "All" and counters ("Groups 6"), no search field in the header, a floating glass tab bar (Calls / Chats / Settings) and story rings around avatars that have stories.
- **iOS chat header.** The clip has a classic "<" with the counter "2", a centred title with the badge and the avatar on the right. According to the existing clip plan (`pipeline/clips/profile_badge/script.json`, `taps.json`), 13.2 uses a glass circular back button, so the counter's look and the title layout will differ. Verify on the first take.
- **iOS status bar.** The clip shows a notched iPhone with a 390 pt width. The remake uses the iPhone 18 Pro (402 pt, Dynamic Island).
- **Times.** The clip shows "9:40" / "10:30" without AM/PM. The en demo setup uses 12-hour time ("9:41 PM" in the iOS sample, "10:30 PM" on Android), so the time labels get wider.
- **Android chat-list header.** The clip has a blue action bar with a ☰ drawer button, "Telegram", a search icon and the folder tabs inside the blue bar. The current 13.2.0 (sample `android-13.2.0-demo-boot-chatlist.png`) has a large "Telegram" title with the account's own star, ⋮, a rounded "Search Chats" field, a floating bottom bar (Chats / News / Settings / Profile) and a FAB, and no drawer button. The folder tabs sit below the search field (per the advanced_chat_management plan).
- **Android chat header.** The purple themed toolbar with ←, avatar, title, phone and ⋮ is probably still similar in 13.2.0. Verify the toolbar style (it may be blurred) and that the badge colour follows the chat theme.
- **Android status bar.** The clip's status bar is blanked. The remake shows SystemUI demo mode (10:30, Wi‑Fi, battery) as the requirements say.
- **Sticker time capsule.** No time capsule is drawn under the outgoing sticker on either platform. The current apps draw "9:40 ✓✓" / "10:30 ✓✓" there, so it was removed in post or by the old build. The remake will show it unless demo mode hides it.
- **Android header avatar.** Per the animated_userpics plan, Android 13.2.0 draws the chat-header avatar static; the original animated it. Only the list row may still animate.
- **Post-production elements.** The 3D flying star, its recolouring to the target badge, and the hiding of both real badges during the flights were added in post. They are not app UI.
- **Chat theme.** The purple per-chat theme with this wallpaper may no longer exist as a selectable theme (chat themes are now emoji themes or gift themes, downloaded from the server). The exact original theme is unknown.
- **Unchanged elements.** The blue list badge for Premium users is still the same in 13.2 (see the sample's blue star after "Emma Torreaux"). The iOS row highlight and the Android ripple are still the platforms' own feedback.
- **Fonts.** SF Pro (iOS) and Roboto (Android) are probably unchanged; sizes and paddings will differ on the 402 pt / 402 dp screen.

## 9. Demo-mode requirements

Seed offline:
- **Own account:** Premium. This is needed to show the transcription UI; the badge itself does not require it. The own name is never visible.
- **Contact "Premium User":**
  - Premium flag set, **no emoji status**, so the default Premium star renders and not a custom emoji;
  - presence online, frozen (green dot in the list, "online" in the header);
  - avatar: the video (woman blowing a kiss) or its first frame as a still (see "Video avatar" below);
  - a purple per-chat theme with the wallpaper of §5;
  - the last message is lyric bubble 3's replacement (outgoing, read ✓✓).
- **Messages in the Premium User chat**, all under "Today" with strictly increasing timestamps. In the original they show 9:40 on iOS (one minute before the 9:41 clock) and 10:30 on Android:
  1. Incoming voice note, 0:12, with any waveform. No audio is needed; do not reuse the original's audio. It carries a final transcription = replacement 1, shown **expanded** at launch with the "^" collapse button, and no "rate transcription" prompt.
  2. Outgoing sticker: the Utya duck TGS (§5), read.
  3. Incoming text = replacement 2.
  4. Outgoing text = replacement 3, read (✓✓).
  Optionally add older messages from an earlier day above "Today" so the list has no empty area above the pill.
- **Chat list, in this order:**
  - Saved Messages, pinned, last message the file "docs.pdf", dated Sunday;
  - Alicia Torreaux: 1 unread, today, preview = replacement A;
  - Premium User;
  - Digital Nomads: a group, muted, 2 unread, last message from the member "Jennie" at 8:59, preview = replacement B;
  - Alexis Cantrell: iOS shows a sticker sent with 😅 ("😅 Sticker", Monday), Android shows "Amazing!" (Tuesday). Unify across platforms (user choice);
  - Max Callan: Android only, Monday, "But first, it’s time for a long lunch break" (fix the original's "brake"). On the 603 pt window iOS may show this 6th row too.
  - Avatars as in §5.
- **Folders:** Work, Groups, Channels, Bots, plus "All Chats" / "All" (selected).
- **Counters:** the iOS back-button counter "2" and the folder counter "Groups 2" come from the seeded unread state. Seed so that the app computes 2 (for example two unread chats, Alicia and Digital Nomads, with muted chats included in the badge settings). Verify on the first take.
- **Clock:** freeze it on a weekday after Tuesday (e.g. a Wednesday) so that Sun, Mon and Tue render as weekday names. Status bar 9:41 (iOS) / 10:30 (Android).

Must work without network:
- the chat theme and its wallpaper pattern come from local files;
- the sticker TGS and the avatar MP4/JPEGs come from local files;
- the transcription is seeded. Never tap it: a tap calls `transcribeAudio` and spins forever offline;
- no "Connecting…" or "Updating…" in either header, and presence never refreshes.

Framing (important): in the original, the newest message (lyric bubble 3) ends ≈ 16 pt (iOS) / ≈ 14 dp (Android) above the bottom edge of the window, and the "Today" pill sits ≈ 12 pt under the nav bar. On the 402 × 874 pt screen the input panel is at ≈ 800 pt and the newest message is bottom-anchored just above it, i.e. below the 603 pt window. The remake therefore needs a **demo-only chat bottom inset** of about 200 pt, tuned so that the newest message's bottom edge lands at ≈ 585 pt of the window. The inset must apply both at launch and when the chat is pushed again from the list. A scripted scroll offset is not enough: the push re-opens the chat at the bottom, and the loop would break.

Sticker:
- Define the sticker's **end frame N_end** as the first frame of its final neutral-with-heart pose, ≈ 138 frames (≈ 2.3 s) after the animation starts in the original. The TGS's tail after N_end (the slight heart pulse) is never shown.
- In the start state the sticker shows N_end, held still, as in the iOS original f0–29 (which shows the end pose). Looping must be off (the "loop animated stickers" setting off, or a demo override).
- When the chat appears on the push, restart it from frame 0 (`command: playSticker`), play it to N_end and hold it there. Android resumes the sticker instead of restarting it (original), so force the restart there too.
- N_end must be reached ≥ 24 frames (0.4 s) before the end, which is why the recommended timeline below pushes the chat at f138, so that N_end ≈ f276. In the original, with the restart at ≈ f152, the end pose arrives at f290, too late for the 0.4 s rule.

Video avatar: a static avatar (the video's first frame) is recommended. Then the seam has no avatar motion (both originals jump there, §6), and Android 13.2.0 shows the header avatar static anyway (per the animated_userpics plan). If iOS keeps the video, the header video must be at the same phase at f0 and f299 (e.g. a 5.0 s or 2.5 s loop restarted by the script), and the list row's video must not visibly jump while the list is on screen.

Star flight (the old post-production effect). The options are:
- **(a)** a demo-only `effect` (proposed name `badgeStarFlight`). It renders Telegram's own Premium 3D star (iOS: the SceneKit `star2` scene used by `PremiumStarComponent`; Android: `models/star.binobj` through the GL star renderer) along the path of §3.1. It hides the real badge at the source from the launch and at the destination until the landing, then cross-fades the badge in. The badge positions come from live targets (`chat.title.badge`, `chatList.row:Premium User.badge`), so translations and RTL need no coordinates.
- **(b)** the `badgePulse` stand-in proposed in the existing `pipeline/clips/profile_badge/script.json` (the badge scales to 1.25, no flight).
- **(c)** drop the effect and show only the real badges and the transitions.

Recommended: (a), because the flight is the clip's hero. This is a user decision.

Parameters measured on the old clip, to rescale to 402 pt:
- a pop to ×1.2 for one frame;
- the flight lasts 35–36 frames, along with the screen transition;
- the peak size is ≈ 43 % of the screen width, at ≈ 35 % of the flight;
- one full turn about the vertical axis (edge-on at ≈ 15 % and ≈ 55 % of the flight), plus one more half-turn on arrival on the push;
- colour: the source accent → the 3D gradient (magenta #C260C3, violet #9E60D7, blue #6C7AED; the push starts blue #4275FC) → the destination accent;
- the landing shrinks from ≈ 2.5× to 1× over 35–45 frames.

Taps: the original shows no ring and no cursor, but the requirements ask for every touch to be visible, so add rings.
- **Back:** `tap nav.back` (the iOS glass back button / the Android ←). Finger down at f26 (0.433 s), up at ≈ f31; the pop and the star launch follow at ≈ f30–32. The ring approaches from ≈ f2.
- **Row:** `tap chatList.row:Premium User`, with the touch point on the row next to the badge. In the Android original the ripple's origin was just under the badge, at ≈ 50 % of the row width. In the iOS original the touch-down (row highlight) is at f147. Recommended for the remake: finger down at **f132** (2.200 s), when the highlight/ripple shows; up at ≈ f137, so the push starts at ≈ f138. The ring approaches from ≈ f108, just after the list badge has settled (f104), and the release ring is gone before ≈ f155.

Scripted interactions. Recommended shared timeline for both platforms (60 fps, 300 frames, source frame indices). It follows the iOS original except that the second touch is 15 frames earlier, so that the sticker can finish 0.4 s before the end:
1. f0–25: static chat (start state; the back ring approaches from ≈ f2).
2. f26: tap back (ring), release at f31 → pop f31–66 with the star flight (title → row). Original: star pop f30, slide f32–66.
3. f67–104: the star lands on the list badge.
4. f105–131: list hold (the row ring approaches from ≈ f108). Original: f105–146.
5. f132: tap the row (ring plus the app's highlight), release at f137 → push f138–173 with the star flight (row → title). The sticker restarts from frame 0 when the chat appears (≈ f138). Original: touch f147, push f154–189.
6. f174–218: the star lands in the header. Original: f190–234.
7. f219–275: the sticker finishes (wink) and reaches N_end at ≈ f276. Original: end pose at f290.
8. f276–299: static end hold (24 frames) = start state. Original: f290–299.

If the app's transitions are longer than 36 frames: absorb a longer pop in the list hold, and for a longer push move the row touch earlier by the difference, so that the 24-frame end hold stays. If the sticker's N_end turns out longer than ≈ 138 frames, move the row touch earlier by the difference (the list badge must still have settled before the ring appears).

Android length: the old Android clip has 299 frames and its own beats (back f89, row touch f194, push f204, end hold f292–298). The recommendation is to align Android to the shared 300-frame timeline above; the original Android sticker phase cannot loop anyway, and its 7-frame end hold is also shorter than 0.4 s. If the Android length must stay 299 frames, drop one frame of the end hold.

**Lyric replacement (recommendation).** Replace every lyric slot with original, non-lyric text of similar length and tone: warm, playful, star-themed, and on topic for the badge. Examples (EN):

| slot | original | replacement (EN) | characters |
|---|---|---|---|
| lyric bubble 1 (voice transcription) | song lyric, 48 characters, 2 lines | Look at my name, I got a shiny new star today! | 46 |
| lyric bubble 2 (incoming) | song lyric, 41 characters, 2 lines | It sparkles next to my name in every chat! | 42 |
| lyric bubble 3 (outgoing) | song lyric, 45 characters, 2 lines, ellipsis | Wow, it really shines in my chat list too... | 44 |
| Alicia Torreaux preview (repeats lyric bubble 2) | song lyric, 41 characters | Are we still meeting for coffee at noon? | 40 |
| lyric preview 4 (Digital Nomads, from Jennie) | song lyric, 40 characters | Who's up for a sunset hike this weekend? | 40 |

The Premium User row's preview follows replacement 3 automatically, because it is the chat's last message. Do not reuse the original voice audio either. The existing clip files `pipeline/clips/profile_badge/plan.md`, `profile.ios.json` and `profile.android.json` (written before this storyboard) still contain the original lyric lines; replace them with these texts.

## 10. Localization

UI strings (from the language pack):
- iOS:
  - `Presence.online` "online"
  - `Weekday.Today` "Today" (verify that the chat date header uses it)
  - `DialogList.Title` "Chats"
  - `Common.Edit` "Edit"
  - `Common.Search` "Search"
  - `ChatList.Tabs.AllChats` "All Chats" (13.2 shows `ChatList.Tabs.All` "All")
  - `DialogList.SavedMessages` "Saved Messages"
  - `Message.Sticker` "Sticker"
  - `Weekday.ShortSunday` / `Weekday.ShortMonday` / `Weekday.ShortTuesday` "Sun" / "Mon" / "Tue"
  - the duration "0:12", the times and the counters are formatted by the app
- Android:
  - `AppName` "Telegram"
  - `Online` "online"
  - `FilterAllChatsShort` "All" (`FilterAllChats` "All Chats")
  - `SavedMessages` "Saved Messages"
  - `SearchChats` "Search Chats" (the 13.2.0 header)
  - the date header "Today" (verify the key; `MessageScheduleToday` is the scheduled-messages variant)
  - weekday short names and times come from LocaleController
- The folder titles "Work", "Groups", "Channels" and "Bots" are user folder names, i.e. content strings. Android's matching suggestion strings `FilterGroups`, `FilterChannels` and `FilterBots` can serve as the translation source.

Content strings (per-language profile):
- Names: "Premium User" is descriptive, so translate it but keep it short; keep "Alicia Torreaux", "Alexis Cantrell", "Max Callan" and "Jennie"; translate or keep "Digital Nomads" (group).
- The file name "docs.pdf" (keep).
- Messages: the five replacement texts (§9) instead of the lyrics, "Amazing!", and "But first, it’s time for a long lunch break" (with the original's "brake" fixed).
- **Recommendation (repeated from §9):** do not translate or reuse the song lines in any language. Translate the original replacement texts, and keep each at its slot's length: bubbles ≤ 2 lines, previews about one list line.

Length / timing notes:
- The badge must stay visible after the name. A long translation of "Premium User" can truncate in the iOS header and in the list row before the badge, so keep it ≤ ≈ 16 characters (or keep the English name).
- Each bubble must stay ≤ 2 lines on both platforms. A third line pushes the outgoing bubble out of the window, because it already ends 16 pt above the edge.
- List previews wrap to 2 lines on iOS and are ellipsized on Android, which is fine. 12-hour formats ("9:40 AM") and longer weekday names widen the right column.
- RTL (ar, fa, he): the badge sits left of the name, the transitions mirror (the chat pops to the left), and the star's path mirrors. The effect must use the live badge positions.
- The star flight and the sticker do not depend on the language, so timing is the same in every language.

## 11. Verification

Independent check against the frames, motion.csv, ffprobe and the source MP4s (both platforms).

What was checked:
- **ffprobe** (`-count_frames`): iOS 1170 × 1754, 300 frames read, 60/1, 5.000 s, H.264 Main@4.0, yuv420p, bt709, no audio stream. Android 720 × 1074, 299 frames read, 60/1, 4.983 s, same codec. Matches §2 and the table in `docs/final-requirements.md` §6.
- **Frame indexing:**
  - `all/NNNN.png` equals ffmpeg's `select=eq(n\,N)`: iOS n = 150 and Android n = 194 were decoded and compared, with a difference of 0.0 (the neighbouring frames differ);
  - first.png = frame 0, and last.png = frame 299 (iOS) / 298 (Android);
  - motion.csv line i = |f(i+1) − f(i)|: confirmed on the decoded frames, e.g. iOS line 146 = the highlight visible in f147, Android line 58 ≈ 0 = f59 repeating f58.
- **Seam:** seam.txt gives iOS 1.64113 and Android 2.96561. Recomputed from the decoded first and last frames: 1.639 / 2.969 (a different grey conversion). The breakdown in §6 was confirmed with region differences and a status-bar level trace: iOS f0–10 at level 0, f170–299 mostly +1; Android f0 1.3 levels darker in the wallpaper strip.
- **Motion onsets** (value > 0.3 after ≥ 10 lines ≤ 0.3):
  - iOS: lines 10 (0.86, flicker), 113 (0.77, flicker), 146 (0.30, row highlight → row 6), 226 (0.32, the heart floating → §3.2), 239 (0.48, flicker plus sticker) and 253 (0.44, flicker).
  - Android: lines 38 (0.31, sticker kiss → blow), 59 (0.33, the sticker after the repeated frame), 73 (0.31, sticker wing down), 138 (0.75, flicker), 174 (0.74, flicker) and 202 (0.31, row highlight / push start → rows 6–7).
  - The four big transitions (iOS lines 31 and 153, Android lines 89 and 203) follow quiet stretches shorter than 10 lines and are rows 3 and 8 (iOS) and rows 3 and 7 (Android).
  - Every onset is explained within ±6 frames, and every row that moves has motion. No unexplained onsets.
- **Strings:** compared verbatim on native frames iOS f0, f60, f120, f150, f240 and f299, and Android f0, f86, f126, f150, f198 and f294 (plus the contact sheets and 2× crops for "😅 Sticker", "Mon" and the Max Callan line). All non-lyric strings in §4 are correct, and the lyric slots are in the same places and have the same line counts on both platforms. They were checked but are not transcribed.
- **Region / status bar / theme:** iOS top region with a visible status bar, light theme with a purple chat theme. Android top region with a blanked strip (standard deviation 0 in rows 0–59), light theme with a purple chat theme. Correct.
- **Assets:** 5 avatars plus Saved Messages, the video avatar (30 fps, confirmed in both the header and the list row), the duck sticker (60 fps, outgoing, no time capsule), the voice message, the wallpaper/theme, the two badge colours per platform, the flying star, the icons and the touch feedback. No reactions, stories, tap rings, cursors or keyboard. Neither app tree bundles the duck sticker; the 3D star models were found in both trees.

What was wrong in the brief and is corrected here:
1. "Purple name colour": the name is black (iOS) / white (Android). Purple is the chat theme's accent on the badge, "online", the back button and the ticks.
2. "A swipe/transition to the chat list": there is no finger, swipe, highlight or ring; it is a back navigation (row 3).
3. "A duck sticker reacting with hearts": the viewer's own outgoing Utya sticker blows a kiss with one heart, then winks. It restarts on the push on iOS and resumes on Android.
4. "A return to the chat": it happens through a touch on the row, shown only by the app's highlight (iOS) / ripple (Android); there is no tap indicator.

Reconciliation with the pre-storyboard `pipeline/clips/profile_badge/script.json` and `taps.json`:
- iOS back at 0.52 s (f31): here the star pops at f30, leaves at f31 and the slide starts at f32, so it is within ±2 frames.
- iOS row tap at 2.43 s (f146): the highlight is first visible in f147 (146 is the motion.csv line index), and the push slide starts at f154.
- Android back at 1.50 s (f90): correct.
- Android row at 3.27 s (f196): the ripple is first visible in f194 and the push starts at f204 (3.40 s).
- "The sticker plays once on each chat appearance" is true for iOS only. Android resumes the sticker, so the remake must force a restart.
- taps.json is an estimate; no ring existed in the old clips. The chat framing problem in §9 is not handled by "scrolled to the bottom".
- The script's loop note assumes a sticker of ≤ 1.8 s. The measured animation runs ≈ 2.3 s up to its end pose (N_end ≈ 138 frames). This storyboard therefore recommends the row touch at f132 (not f147) and a 24-frame end hold (§9), to meet the "motion < 0.15 in the last 0.4 s" rule of `docs/final-requirements.md`.

Second look at native full frames (iOS last.png = f299, Android f86 and f198): the strings and lyric-slot positions are as in §4. The Android ripple circle is centred on the row at x ≈ 360. The iOS nav background around the title is uniform (no patch left by the post-production star); f299 is only +1–2 levels brighter overall.

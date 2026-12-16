# animated_userpics — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/animated_userpics.mp4`, `premium_promo_videos/android/animated_userpics.mp4`.
All frame numbers are SOURCE frame indices (60 fps, frame 0 = first frame). In motion.csv, line k (pts = k/60) is the difference of frame k vs frame k-1.
"~" marks a boundary estimated to ±3 frames (soft fades / overlapping motion). Everything not readable from the frames is marked **unknown**.

## 1. Summary

The clip sells **Animated Profile Pictures** (video avatars). Skye Simmons (Premium user, star badge) has a looping video avatar of a woman blowing soap bubbles. The viewer starts in the light-theme chat list where Skye's small avatar is already moving. Her avatar pops out (scales to ~2x) and a ring pulses from it, which also works as the tap. The chat opens and the enlarged avatar flies into the chat header. The chat has a custom pink theme and three messages about her profile video, plus an animated illustration of a chat list full of animated duck avatars. Then the header avatar pops and pulses (tap). The profile opens with the video expanding to a full-width header, and it plays to its punchline (a burst of bubbles). The clip slides back to the chat list, which is identical to the first frame, so it loops. What the viewer should notice: a video avatar moves everywhere (chat list, chat header, profile), and it makes the user stand out "among other chats".

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1170 × 1754 (390 × 584.7 pt @3x) |
| duration | 8.000 s |
| frame count | 480 (0–479) |
| fps | 60. Mixed effective rates: the video avatar (list, header, profile) runs at 30 fps (motion.csv alternates high/low), the duck illustration changes 3 of every 4 frames (~45 fps), and the push/pop/profile-open transitions run at a full 60 fps |
| region | **TOP** of the phone screen: status bar, then nav bar, then content; cut off mid-content at the bottom. Confirms the placement fact. |
| status bar | visible. "9:41", cellular 4 bars, Wi-Fi, full battery. Black on light screens; white over the profile video (frames ~276–455) |
| theme | Day (light) app theme. The chat with Skye uses a custom pink/purple-to-peach gradient wallpaper with a doodle pattern and pink accent (a chat theme) |
| seam (first vs last) | 1.29971 |
| loop clean | **no** (near-clean). The only differences are compression noise and the avatar-video phase; the dimming has fully faded (mean luma first 234.47 / last 234.54) |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 (360 × 537 dp @2x) |
| duration | 8.000 s |
| frame count | 480 (0–479) |
| fps | 60 (same half-rate pattern as iOS) |
| region | **TOP** of the screen: status-bar area, then action bar, then content. Confirms the placement fact. |
| status bar | **not visible as such**. The top ~55 px (~27 dp) is plain app-bar colour (blue `#517DA2`-like in the list, mauve in chat, video in profile) with **no time or icons** |
| theme | Day (light) blue classic theme. The chat with Skye uses the same pink gradient doodle chat theme (mauve header) |
| seam | 2.72825 |
| loop clean | **no**. In the last frame a 4–5 px sliver of the outgoing profile screen is still at the right edge (x≈715–719; column luma ~205 vs 255 at frame 0), and the dim overlay has not fully faded (mean luma 210.32 vs 210.69 at frame 0). motion.csv is still about 2.0 at frame 479 |

## 3. Timeline

### iOS
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 29 | 30 | Static hold on the Chats list (All Chats tab selected) | no | Only Skye's small avatar (video avatar, loops: she lifts the wand) |
| 2 | 30 | 0.500 | 36 | 7 | Skye's avatar scales up from 60 pt to ~112 pt diameter (≈1.9x), centred on its own position, and gets a thin white rim and soft shadow. It overlaps her name/preview and the Monica and Study Group rows | no | Skye avatar (scale), avatar video |
| 3 | 37 | 0.617 | ~92 | ~56 | A light-blue (accent blue, ~35% alpha) ring, ~8 pt thick, expands outward from the enlarged avatar's edge to roughly 2x its radius and fades out. This is the tap on Skye's avatar/row | **yes**: expanding ring around Skye's enlarged avatar (left column, row 3) | ring, avatar video (the enlarged avatar video blowing bubbles pushes motion.csv just over 0.3 at ~71–84; no new event) |
| 4 | ~92 | 1.53 | 119 | ~28 | Hold: enlarged avatar stays over the list | no | avatar video only |
| 5 | 120 | 2.000 | 147 | 28 | Push into the chat: the chat screen slides in from the right, and the list moves left with a dimming shade. The enlarged avatar flies up-right while shrinking and lands as the 37 pt nav-bar avatar (top-right) by ~142 | no | chat screen, list, dim, flying avatar |
| 6 | 148 | 2.467 | 184 | 37 | Chat static. The animated illustration (outgoing, right) starts at 149: the mini chat-header card morphs/zooms (149–~170) into a vertical list of duck avatars that scrolls upward (~170–240) | no | illustration, nav-bar avatar video |
| 7 | ~182 | 3.033 | ~190 | ~9 | Nav-bar avatar scales up ~1.7x about its centre (overlaps the wallpaper below the nav bar). Verified on single frames: static to 181, visibly larger at 182–183, ~160 px wide by 184 (was 105 px at 180). Masked in motion.csv by the illustration | no | header avatar (scale) |
| 8 | ~187 | 3.12 | ~246 | ~60 | A pink ring (theme accent, low alpha) expands from the enlarged header avatar and fades. This is the tap on the header avatar | **yes**: ring around the chat-header avatar (top-right) | ring, illustration scrolling, avatar video |
| 9 | ~240 | 4.00 | 268 | ~29 | Illustration morphs back from the list to the mini chat card (card complete with yellow sparkle stars at 264). Avatar stays enlarged | no | illustration, avatar video |
| 10 | 269/270 | 4.483 | ~296 | ~27 | Open the profile: the header avatar expands into the full-width (390 pt wide, ~390 pt tall) profile video with rounded top corners. The profile (buttons row, username card) slides in. "Back" appears, and the name/online text moves into the bottom-left of the video | no | avatar → header video, profile content, nav |
| 11 | ~297 | 4.95 | 448 | ~152 | Profile hold. The video plays: she opens the bubble bottle (~276–330), lifts the wand (~336–350), and blows (~355–420), then bubbles fill the frame (~420–448). The first of 5 segment indicators under the status bar fills from ~28% (288) to ~90% (444) | no | profile video, segment-1 progress |
| 12 | 449 | 7.483 | ~466 | ~18 | Return: the profile slides out to the right, revealing the **Chats list** (the chat screen is skipped) under a dim shade. The list comes in with iOS parallax from the left (at frame 456 it is still offset so the avatars are off-screen left). No highlight on "Back" | no | profile layer, list (parallax), dim |
| 13 | ~466 | 7.77 | 479 | ~14 | Dim fades out; the list settles to the start state | no | dim, Skye's small avatar video |

### Android
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 29 | 30 | Static hold on the chat list (tab "All") | no | Skye's small avatar video |
| 2 | 30 | 0.500 | 36 | 7 | Skye's avatar scales up from ~54 dp to ~100 dp (≈1.9x) about its centre, with a white rim (same frames as iOS; verified on single frames 28–43) | no | avatar |
| 3 | 37 | 0.617 | ~92 | ~56 | Light-blue ring expands from the enlarged avatar and fades (tap) | **yes**: ring around Skye's avatar (row 3) | ring, avatar video (avatar-video motion crosses 0.3 at ~69–82; no new event) |
| 4 | ~92 | 1.53 | 120 | ~29 | Hold with the enlarged avatar | no | avatar video |
| 5 | 121 | 2.017 | ~147 | ~27 | The chat slides in from the right over the dimmed list. The enlarged avatar flies and shrinks into the header avatar at the **left**, next to the back arrow | no | chat, list, dim, avatar |
| 6 | 148 | 2.467 | 184 | 37 | Chat static; illustration plays (card → duck list, scroll) | no | illustration, header avatar video |
| 7 | ~183 | 3.050 | ~190 | ~8 | Header avatar scales up ~1.4x and overlaps the action bar bottom edge (static to 182, larger from 183; masked in motion.csv by the illustration) | no | header avatar |
| 8 | ~187 | 3.12 | ~246 | ~60 | Pink ring expands from the header avatar and fades (tap) | **yes**: ring around the header avatar (top-left, right of the ← arrow) | ring, illustration, avatar video |
| 9 | ~240 | 4.00 | 269 | ~30 | Illustration returns to the card with sparkles | no | illustration |
| 10 | 270 | 4.500 | ~296 | ~27 | Avatar expands into the full-width profile video header (rounded corners while growing). The info list slides up | no | avatar, profile |
| 11 | ~297 | 4.95 | 448 | ~152 | Profile hold, same video beats as iOS; segment 1 of 5 fills from ~26% to ~89% | no | video, progress |
| 12 | 449 | 7.483 | ~466 | ~18 | Profile slides right, revealing the dimmed chat list (chat skipped); the list enters with a parallax offset from the left | no | profile, list, dim |
| 13 | ~466 | 7.77 | 479 | ~14 | Dim fades. **Not finished at 479**: a 4–5 px profile sliver remains at the right edge (x≈715–719) | no | dim |

## 4. Screens & UI

Order: chat list → chat with Skye Simmons → Skye's profile → chat list.

### iOS — Chats list (frames 0–147, 449–479)
Status bar; nav bar with "Edit" (left, blue), title "Chats", compose icon (right, blue square-pencil). Then a grey rounded Search field, then the folder tab strip (selected tab blue, underlined). Rows: 60 pt avatars, name bold, time top-right, preview 2 lines, separators inset. The pinned Saved Messages row has a grey (pinned) background and a pin icon.

### iOS — Chat (120–296)
Nav bar: back chevron and an unread badge "2" (pink circle), centred title "Skye Simmons" + pink premium star, subtitle "online" (pink), avatar on the right. Below: date pill "Today". Outgoing bubble (light pink, tail right) with time and pink double check. Incoming voice message bubble (white) with a pink play button, pink waveform, duration, a collapse-transcription "^" button (light pink square), and the transcribed text under the waveform. Then the animated illustration (right-aligned, white rounded rect ~170 × 170 pt, no bubble tail, no time). Then an incoming text bubble with emoji.

### iOS — Profile (270–466)
Full-width video header with rounded top corners. 5 segment indicators under the status bar. "< Back" at top-left (white). Name "Skye Simmons" + star (white) and "online" (white 60%) at the bottom-left over the video. Row of 5 rounded white buttons with pink icons: call, video, mute, search, more. A white card: "username" label, "@skye" (pink), QR icon (pink).

### Android — chat list
Blue action bar: hamburger, title "Telegram", search icon. Tabs below in the same bar (white, selected tab underlined white). The pinned Saved Messages row has a grey background and a pin in a circle. Unread badge for Monica is green. The muted Study Group badge is grey. The sender name "Belle:" is in blue inline with the preview.

### Android — chat
Mauve action bar: ←, round avatar, "Skye Simmons" + white star, "online", phone icon, ⋮. Same messages. The outgoing bubble is cream/yellow with an orange double check.

### Android — profile
Video header, 5 segment indicators, ← / phone / ⋮ over the video. Name + star and "online" at the bottom-left. A floating round "message" button (white, chat-lines icon) at the bottom-right of the header. Section "Info" (pink). Row "@skye" / "Username" with a pink QR icon. Row "Notifications" / "On" with a pink switch (on).

### Strings (verbatim)
| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (status bar) | status bar | iOS |
| Edit | ui | nav bar left | iOS |
| Chats | ui | nav bar title | iOS |
| Search | ui | search field placeholder | iOS |
| All Chats | ui (default folder) | tab 1 | iOS |
| All | ui (default folder) | tab 1 | Android |
| Telegram | ui | action bar title | Android |
| Work | content (folder name) | tab 2 | both |
| Groups | content (folder name) | tab 3 | both |
| 2 | ui counter | Groups tab badge | iOS only |
| Channels | content (folder name) | tab 4 | both |
| Bots | content (folder name) | tab 5 | both |
| Saved Messages | ui | row 1 title | both |
| docs.pdf | content (file name) | row 1 preview, with paperclip icon | both |
| Sun | ui (date) | row 1 time | both |
| Monica Dolton | content | row 2 name | both |
| Voice Message | ui | row 2 preview | both |
| 9:41 | content (time) | row 2 time | iOS |
| 10:30 | content (time) | row 2 time | Android |
| 1 | ui counter | row 2 unread badge (blue iOS / green Android) | both |
| Skye Simmons | content | row 3 name (+ blue premium star) | both |
| You should add some motion to your profile too 😁 | content | row 3 preview (iOS: 2 lines, full text) | iOS |
| You should add some motion to your pro... | content (truncated) | row 3 preview, 1 line | Android |
| 9:40 | content | row 3 time | iOS |
| 10:30 | content | row 3 time | Android |
| Study Group | content | row 4 name (+ muted icon) | both |
| Belle | content | row 4 sender line | iOS |
| Belle: | content | row 4 sender prefix (blue) | Android |
| Good question - I am still trying to figu... | content (truncated; full text **unknown**) | row 4 preview | iOS |
| Good question - I am still tryin... | content (truncated) | row 4 preview | Android |
| 8:59 | content | row 4 time | both |
| 2 | ui counter | row 4 muted unread badge (grey) | both |
| Alexis Cantrell | content | row 5 name | both |
| Sticker | ui | row 5 preview, after 😅 | both |
| Mon | ui (date) | row 5 time | iOS |
| Tue | ui (date) | row 5 time | Android |
| Garth Yates | content | row 6 name | Android only |
| Latest gravitational wave observatory tests | content | row 6 preview | Android only |
| Mon | ui (date) | row 6 time | Android only |
| 2 | ui counter | chat nav back badge | iOS |
| Skye Simmons | content | chat header title (+ star) | both |
| online | ui | chat header subtitle | both |
| Today | ui | date pill | both |
| Omg your profile video is so cute! | content | outgoing bubble (2 lines: "Omg your profile video is / so cute!") | both |
| 9:40 | content | outgoing time, then ✓✓ | iOS |
| 10:30 | content | outgoing time, then ✓✓ | Android |
| 0:12 | content (duration) | voice message | both |
| Now, I guess, it is way easier to find me among other chats | content (voice transcription) | voice bubble (2 lines: "...easier to / find me among other chats") | both |
| 9:40 / 10:30 | content | voice bubble time | iOS / Android |
| You should add some motion to your profile too 😁 | content | incoming bubble (2 lines: "...motion to / your profile too 😁") | both |
| 9:40 / 10:30 | content | incoming time | iOS / Android |
| Back | ui | profile nav left | iOS |
| Skye Simmons | content | profile name over video (+ star) | both |
| online | ui | profile status | both |
| call | ui | profile button 1 | iOS |
| video | ui | profile button 2 | iOS |
| mute | ui | profile button 3 | iOS |
| search | ui | profile button 4 | iOS |
| more | ui | profile button 5 | iOS |
| username | ui | profile info card label | iOS |
| @skye | content | profile username (pink on iOS) | both |
| Info | ui | profile section header (pink) | Android |
| Username | ui | caption under @skye | Android |
| Notifications | ui | profile row | Android |
| On | ui | caption under Notifications | Android |

The animated illustration contains no readable text: only grey placeholder lines and a blue star.

## 5. Assets

| asset | type | description | animated | where | platform | origin |
|---|---|---|---|---|---|---|
| Skye Simmons video avatar | avatar (video) | Young blonde woman, pink heart-shaped sunglasses, pink off-shoulder top, pearl bracelet, shell necklace, olive/khaki studio backdrop. She opens a magenta soap-bubble bottle, lifts an orange wand, and blows bubbles that fill the frame. Square; estimated loop length ~4.2 s (from the profile progress bar; exact value **unknown**) | yes | list row, chat header, profile header | both (identical footage) | custom (stock-like footage); needs the source file. Profile video must be ≥ ~3 s of the playback window |
| Monica Dolton avatar | avatar (photo) | Young woman, long dark hair, orange/rust top, green foliage background | no (static as far as visible) | list | both | custom |
| Study Group avatar | avatar (illustration) | Cartoon Einstein-like old professor, white hair, glasses, green jacket, arms crossed, blue-green gradient with faint maths formulas | no | list | both | custom |
| Alexis Cantrell avatar | avatar (photo) | Dark, almost black photo of a hooded figure / gas-mask-like silhouette | no | list | both | custom |
| Garth Yates avatar | avatar (photo) | Young man, dark tousled hair, white shirt | no | list | Android only | custom |
| Saved Messages avatar | icon | White bookmark on blue gradient circle | no | list | both | Telegram bundled |
| Animated "chat list with duck avatars" illustration | sticker or GIF (type **unknown**) | White rounded rectangle. Phase A: mini chat header (blue back chevron, grey title line + blue star, Utya duck in a black top hat avatar) over a pink-to-blue gradient chat with two placeholder bubbles. Phase B: zooms into a vertical list of duck avatars (duck with black glasses on teal, sleepy duck on yellow, duck with eyelashes on green, top-hat duck, plain duck on pink) with grey placeholder lines, scrolling. Phase C: returns to A with yellow sparkle stars | yes | chat, right-aligned (outgoing side) | both | probably Telegram's own premium promo art using Utya duck characters; source file **unknown**. Request as WebM/TGS/MP4 |
| 😁 | emoji | beaming face with smiling eyes | no (Apple-style static on both) | list preview + incoming message | both | system/Telegram emoji set |
| 😅 | emoji | grinning face with sweat | no | "Sticker" preview | both | emoji set |
| Premium star badge | icon | 5-point star; blue in list, accent pink (iOS chat) / white (Android chat, profile) | no | after Skye's name | both | Telegram bundled |
| Pink doodle chat wallpaper | wallpaper | Pattern (crystals, moon, bunny, hearts, stars, planet) over a lilac → pink → peach diagonal gradient | no | chat | both | Telegram bundled chat theme (cloud wallpaper pattern; exact theme/emoticon **unknown**) |
| Waveform | ui | voice message waveform (pink on iOS, light pink on Android) | no | chat | both | rendered by app |
| Paperclip, pin, mute, compose, search, call, video, bell, magnifier, dots, QR, chat-bubble FAB, toggle | icons | standard UI icons | no | various | both | Telegram bundled |
| Tap ring | overlay | Expanding circular ring, accent blue in list, pink in chat | yes | over the avatar | both | post-production overlay (not app UI) |
| Avatar "pop" | overlay | Enlarged avatar copy with white rim + shadow, then a fly-to-header shared-element move | yes | list → chat | both | post-production (not in-app behaviour) |

## 6. Loop

- iOS seam 1.30 (not ≤0.5). The last frame matches the first except for JPEG/H.264 noise and the phase of Skye's video avatar (in both she holds the wand at her chest). The dim overlay fully faded by ~474.
- Android seam 2.73. The dim has not quite faded at 479, and a 4–5 px vertical sliver of the outgoing profile is still visible at the right edge, so the loop pops.
- Required end state = start state: the Chats list at scroll offset 0, "All" folder selected, no dim, no pressed row, the same unread counters (Monica 1, Study Group 2, iOS Groups tab 2), and Skye's small avatar at the **same video phase** as frame 0.
- How the scenario returns: it navigates list → chat → profile and then jumps straight back to the list (pop-to-root, as a slide-right of the profile). Nothing in the list changes, because opening Skye's chat does not change her row: she has no unread messages. For the remake: (a) pop to root with an animation, or end with a hard return to the list and make sure the transition finishes ≥ 10 frames before 479; (b) make the avatar video length divide the clip, or restart the avatar video at a known phase so frame 479 → frame 0 is continuous (e.g. a 4.0 s loop = 240 frames, twice per 8 s clip); (c) the illustration in the chat is not visible at the seam, so its phase is free.

## 7. iOS vs Android

- Timing is identical to within one frame: list avatar pop 30 and ring 37 on both; the push starts at 120 (iOS) vs 121 (Android, only 0.5 luma change at 120); header pop ~182 vs ~183. Total 480 frames both.
- List: iOS shows nav bar "Edit / Chats / compose" + Search field + tabs "All Chats…" with the Groups badge "2". Android shows the action bar "Telegram" with hamburger + search and tabs "All…" with no badge. Android shows 6 rows (adds Garth Yates); iOS shows 5.
- Times: iOS 9:41 / 9:40 (status-bar time 9:41); Android 10:30 everywhere (no status bar). Alexis Cantrell: "Mon" on iOS, "Tue" on Android.
- Previews: iOS shows 2-line previews (Skye full text; Study Group sender on its own line). Android is 1 line, truncated, with "Belle:" inline.
- Unread badge colour: blue (iOS) vs green (Android, old style).
- Chat header: iOS has a centred title, the avatar on the right, and a back badge "2". Android has a left-aligned title, the avatar left next to ←, and phone + ⋮ icons. The tap ring is therefore top-right on iOS and top-left on Android.
- Bubbles: outgoing light pink (iOS) vs cream/yellow (Android). Double check pink (iOS) vs orange (Android).
- Profile: iOS has the "Back" text, a 5-button row (call/video/mute/search/more) and a username card. Android has ← / phone / ⋮, a floating message button, "Info" with @skye/Username and Notifications/On + switch.
- Status bar visible on iOS; blank on Android.

## 8. Old-design elements

- iOS: the pinned chat has a grey row background. The nav bar has the "Edit" text button and a compose icon, with the large grey Search field and folder tab strip below. The current iOS client (telegram-ios-master) may use different chat-list header chrome, so the exact current look must be checked in the build (**unknown** from the frames). iOS-15/16-era chat bubbles with tails. Profile: the 5 rounded action buttons with lowercase labels and the "username" card are close to current, but the header styling (video with rounded top corners, segment bar style) may differ. The current profile likely shows extra rows and buttons (**unknown**). The Back-to-list slide is an edit, not native behaviour.
- Android: classic blue action bar "Telegram" with a hamburger, tabs in the action bar, and a green unread badge. Old profile with a floating message FAB, the "Info" section and a Notifications switch row. The current Android (tmessages-beta-private) profile uses an action-button row and a new header layout (**to verify** in the build). Roboto old metrics.
- Both: the status bar treatment, emoji style, and the premium star colours may differ in current builds. The avatar pop and ring overlays are post-production and must be recreated (they are not in the apps).

## 9. Demo-mode requirements

- Account: Premium user with a light Day theme (iOS default day; Android blue classic day). The status bar on iOS must read 9:41 with full bars, Wi-Fi and battery. On Android a standard status bar is required for the new output (the target spec says a top clip must show the standard status bar).
- Folders: All (Chats) + Work, Groups (unread badge 2 on iOS), Channels, Bots.
- Chats, in order: Saved Messages (pinned, last message file "docs.pdf", date Sun); Monica Dolton (last: Voice Message, 9:41, 1 unread); Skye Simmons (Premium, video avatar, last incoming "You should add some motion to your profile too 😁" 9:40, 0 unread); Study Group (muted group, sender Belle, 2 unread, 8:59); Alexis Cantrell (last: sticker 😅, Mon/Tue); Garth Yates (Android-visible, "Latest gravitational wave observatory tests", Mon). Ideally show the same rows on both platforms in the remake.
- Skye's chat: pink chat theme/wallpaper. Messages: Today. Outgoing "Omg your profile video is so cute!" 9:40, read. Incoming voice message 0:12 with **transcription expanded** ("Now, I guess, it is way easier to find me among other chats", speech-to-text must render offline from a seeded result). The animated illustration (as a sticker/GIF/video message, which must autoplay offline). Incoming "You should add some motion to your profile too 😁" 9:40. Status "online".
- Profile: video avatar (plus 4 more photos for the 5-segment indicator), username @skye. Video avatars must autoplay in the list, chat header and profile without a network (local file).
- Scripted interactions (60 fps): hold 0.5 s; avatar pop + tap ring at the list avatar (0.5–1.5 s); open the chat at 2.0 s with the avatar flying to the header; header avatar pop at ~3.03 s and tap ring at ~3.1 s; open the profile at 4.5 s (avatar expansion); hold until 7.48 s; pop to root (slide) 7.48–~7.75 s; settle by 7.9 s.
- The pop/ring overlays and the fly-to-header move must be implemented as a scripted overlay in demo mode or in post-production.

## 10. Localization

- UI strings (language pack): Edit, Chats, Search, All Chats / All, Telegram (brand), Saved Messages, Voice Message, Sticker, weekday abbreviations (Sun, Mon, Tue), online, Today, Back, call, video, mute, search, more, username, Info, Username, Notifications, On. The folder names Work, Groups, Channels, Bots are user content but should be translated per language.
- Content strings (per-language translation required): names Monica Dolton, Skye Simmons, Study Group, Belle, Alexis Cantrell, Garth Yates; docs.pdf; "You should add some motion to your profile too 😁"; "Good question - I am still trying to figure…" (full text unknown); "Latest gravitational wave observatory tests"; "Omg your profile video is so cute!"; "Now, I guess, it is way easier to find me among other chats"; @skye (keep).
- Length risks: the iOS list preview for Skye wraps to 2 lines (longer languages will truncate). Chat bubbles may grow to 3 lines and push the illustration/last message down, which may crop the last incoming message at the bottom. Longer button labels in the iOS profile row (call/video/mute/search/more) may shrink or truncate. Folder tab names may overflow so the tab strip scrolls, and "Bots" may be cut. Time format (12h vs 24h) and weekday names are locale-dependent. RTL languages mirror the layout and move the tap points.

## 11. Verification

Independent check against the frames, motion.csv, ffprobe and the source MP4s (both platforms).

**Checked**
- ffprobe: iOS 1170×1754, Android 720×1074, both 60/1 fps, 8.000 s, 480 frames. Matches section 2. Seam values 1.29971 (iOS) and 2.72825 (Android) match seam.txt.
- Motion onsets (value >0.3 after ≥10 quiet frames). The frame number is the motion.csv row's pts×60. iOS: 30, 71, 120. Android: 30, 69, 121 (Android frame 120 = 0.50). Onsets 30 and 120/121 match rows 2 and 5. Onset 71/69 falls inside row 3: the enlarged avatar's video (blowing bubbles) crosses 0.3 at ~66–84, and no new event starts there. The profile-open (270) and return (449/450) start without a quiet run before them, and both match their rows.
- Strings: native frames 0, 168, 360 (both) and contact-sheet frames 0–479 checked verbatim. Every list, chat and profile string matches the table (iOS 9:41/9:40, Android 10:30, Mon/Tue, Belle vs Belle:, truncations, call/video/mute/search/more, username/@skye, Info/Username/Notifications/On).
- Region: top on both. iOS status bar 9:41 + signal/Wi-Fi/battery is present. Android top band ~27 dp is plain bar colour with no icons (verified). Light theme with the pink chat theme on both.
- Assets: all visible assets are listed. The iOS chat bubble and Android FAB/phone/⋮ icons are covered by the icon row.
- iOS vs Android differences: spot-checked header layout (avatar right vs left), bubble colours, badge colours, profile layouts, and the extra Garth Yates row. All are confirmed.

**Wrong → corrected**
1. Android list pop was given as 31 and the ring as 36. Frame crops 28–43 show the pop at 30–36 and the ring from 37, the same as iOS. Corrected the Android rows 1–3 and section 7.
2. The header-avatar pop (row 7) was given as 185 on both. Single frames show the avatar static up to 181 and larger from 182 (iOS) / 183 (Android), at ~160 px by frame 184 on iOS. motion.csv hides this because the illustration is moving at the same time. Corrected to ~182 / ~183 → ~190.
3. Android last-frame sliver: was "2–3 px, x≈717–719". The measured value is 4–5 px (x≈715–719, column luma ~205 vs 255). Corrected in sections 2, 3 and 6.
4. fps note: "effective 30 fps for UI parts" was imprecise. Only the avatar video is at 30 fps. The illustration runs at ~45 fps and the transitions at a true 60. Corrected.
5. The return slide omitted the list's parallax entry from the left (at frame 456 the list avatars are still off-screen). Added to row 12 on both platforms.
6. Minor: the green duck has eyelashes. Added to the illustration description, and the demo-mode timing now includes the header pop at ~3.03 s.

**Not changed**: all strings, sizes, seams, screens and assets were correct as written.

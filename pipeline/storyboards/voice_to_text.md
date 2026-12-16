# voice_to_text — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/voice_to_text.mp4`, `premium_promo_videos/android/voice_to_text.mp4`.
Every frame number below is a **source frame index at 60 fps**. Onsets come from motion.csv. Where an onset is given as "~", it was pinned from frames sampled every 2–6 frames, so it is accurate to ±3 frames.

## 1. Summary

The clip demonstrates **Voice-to-Text / Transcription** (Telegram Premium: converting voice and round video messages into text). It is set in a one-on-one chat with **Lane Mccarthy**, who has Premium (star by the name), about hot sauces. Lane sends an incoming voice message. A 3D "→A" glyph pops out of its transcribe button and spins, a tap lands on the button, a progress arc spins, and the bubble expands to show the transcript. Next, Lane sends an incoming round video message, which gets the same tap → loader treatment. It then collapses into a voice-style bubble with a small round video thumbnail and the transcript. At the same moment, the user holds the mic, records a 0:03 voice message and sends it. The user then transcribes their own outgoing message ("Is sweet sriracha ok?"), and Lane reacts to it with a 👍 and its particle effect. Finally the whole chat scrolls up one screen and lands back on the starting layout, so the clip loops. The viewer should notice three things: transcription works on incoming voice, incoming round video and your own outgoing voice; it is one tap on the "→A" button; and the transcript appears inline in the same bubble, with "→A" turning into a collapse chevron "^".

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1080 |
| duration | 11.000 s |
| frame count | 660 (0–659) |
| fps | 60 |
| region | **TOP** of the phone screen: status bar, then nav bar, then chat content, with the input panel at the bottom of the frame. This confirms the placement fact. The frame is not the full phone height: it ends at the input bar, so it is the top ~2/3 of a 402pt-wide screen (720 px / 402 pt ≈ 1.79 px/pt; 1080 px ≈ 603 pt tall). |
| status bar visible | yes: "9:41" on the left; cellular 4 bars, Wi-Fi and a full battery on the right. Black glyphs on a light background, no notch or Dynamic Island drawn. |
| theme | light (Day theme with a violet accent). Nav and input bars are light grey-lilac (#EFEAF0-ish). The wallpaper is a pink→purple→peach gradient with a doodle pattern. |
| seam (first vs last) | 3.62421 |
| loop clean | **no**. The layout is identical, but the animated sticker is in a different phase (see §6). |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 |
| duration | 11.000 s |
| frame count | 660 (0–659) |
| fps | 60 |
| region | **TOP**: a status-bar-height strip, then the toolbar, then chat content, with the input panel at the bottom. This confirms the placement fact. |
| status bar visible | **no icons**. The top ~55 px is a plain purple strip in the toolbar colour, with no time, battery or signal. The remake must add a standard status bar. |
| theme | light chat with a coloured **purple toolbar** (#8466A8-ish) and white title text. Same pink/purple/peach doodle wallpaper. White input panel. |
| seam | 3.3644 |
| loop clean | **no**. Same cause as iOS (sticker phase). |

## 3. Timeline

Baseline motion of 0.7–1.4 between beats comes from the incoming animated sticker playing continuously, and later from the round video playing. Neither is ever static to 0.

### iOS
| # | start f | time (s) | end f | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 58 | 59 | Hold on the start state. "Today" date pill, the outgoing photo+caption, the incoming duck sticker, empty input. | no | sticker animation; header subtitle crossfade "online" → "))) recording" at f8–16 |
| 2 | 59 | 0.98 | 83 | 25 | An incoming voice message (0:06, 9:41) slides up from the bottom. The chat scrolls up ~140 px; the top of the photo goes under the nav bar. | no | message list scroll, new bubble, sticker |
| 3 | ~76 | 1.27 | ~128 | ~52 | The bubble's "→A" transcribe button enlarges into a **3D extruded lilac "→A" glyph**. It floats above the button, rotates around its vertical axis (flips to show "A←", edge-on, then "→A" again) and shrinks back into the button. This is a post-production overlay. | no | 3D glyph (scale, rotation, position) |
| 4 | ~112 | 1.87 | ~150 | ~38 | A tap on the "→A" button of the incoming voice bubble. | **yes**: a large translucent lilac ring centred on the →A button, contracting to the button size and fading | ring |
| 5 | ~132 | 2.20 | ~193 | ~61 | Transcription in progress: a progress arc spins around the →A button and the waveform shimmers (a light wave passes over the bars). | no | arc, waveform shimmer; subtitle crossfade "recording" → "online" at f164–174 |
| 6 | 194 | 3.23 | 215 | 22 | The bubble expands. The transcript "Get some hot ones and something less spicy for my parents." fades in under the waveform, the bubble grows, "→A" morphs into a "^" chevron, the time moves to the text line, and the list scrolls up. | no | bubble height, text alpha, button icon morph, list scroll |
| 7 | 216 | 3.60 | 223 | 8 | short hold | no | sticker |
| 8 | 224 | 3.73 | 250 | 27 | An incoming **round video message** appears at the bottom (0:08 •, mute icon, →A, 9:41). The list scrolls up a lot, so the photo leaves the screen and the sticker is cut at the top. The video autoplays muted from here to f300; motion dips to 0.4 every 5th frame (a duplicated frame in the video source). | no | list scroll, round video playback, sticker |
| 9 | ~246 | 4.10 | ~282 | ~36 | A tap on the round video's "→A" button (bottom-right of the circle). | **yes**: lilac ring on the →A badge of the round video, contracting | ring, video |
| 10 | ~278 | 4.63 | ~300 | ~22 | A progress arc spins around the video's →A. | no | arc, video |
| 11 | 299 | 4.98 | 322 | 24 | (a) The round video collapses into a white bubble: a small round video thumbnail with a play icon, a waveform, "0:08", a "^" chevron and the transcript "Maybe a fiery cherry or a barbecue burner. I don't know actually, you're the expert on sauces." (fades in). (b) At the same time (f301) the **mic button is pressed and held**. The input panel turns into the recording panel: red dot + "0:00", "‹ Slide to cancel", a big purple mic circle bottom-right with pulsing blobs, and a lock pill ("🔒 / ^") above it. The list scrolls up. | **no tap indicator shown for the mic hold**; only the mic icon turns into a purple filled circle at f301–302 | video→bubble morph, text fade, list scroll, input→recording panel morph, mic blob |
| 12 | 323 | 5.38 | 388 | 66 | Recording continues. The timer goes 0:00 → 0:01 at ~f327 → 0:02 at ~f390. The red dot blinks. | no (finger implied held) | timer, red dot, mic blob pulse, sticker |
| 13 | 389 | 6.48 | 411 | 23 | Release / send. The big mic circle moves left into a new **outgoing voice bubble** (lilac, 0:03 •, 9:41 ✓✓, →A). The recording panel collapses back to the "Message" input and the list scrolls up. | no | mic circle flight, new bubble, panel morph, list scroll |
| 14 | ~405 | 6.75 | ~432 | ~27 | The outgoing waveform draws in from left to right. | no | waveform bars |
| 15 | ~418 | 6.97 | ~458 | ~40 | A tap on the outgoing bubble's "→A". | **yes**: lilac ring on the →A of the outgoing bubble | ring |
| 16 | ~446 | 7.43 | ~498 | ~52 | Progress arc around the outgoing →A. Motion is near zero (0.1–0.5), almost a static hold: the partly visible sticker at the top pauses at f~475–488 (motion 0.1), then resumes at f489 (a small onset of 0.3–0.5, not a new beat). | no | arc, sticker (top, partly visible) |
| 17 | 499 | 8.32 | 516 | 18 | The outgoing bubble expands: "Is sweet sriracha ok?" fades in, "→A" morphs to "^", and the list scrolls. | no | bubble height, text, icon, scroll |
| 18 | 517 | 8.62 | 528 | 12 | hold | no | — |
| 19 | 529 | 8.82 | 548 | 20 | Lane **reacts 👍** to the outgoing bubble. A reaction chip (👍 + Lane's mini avatar) appears under the text, the bubble grows and the list scrolls a little. From ~f540 the 👍 reaction effect plays: many thumbs-up emoji in mixed skin tones burst out of the reaction chip, spread over the lower half of the bubble (over the transcript and the play button) and fall past its bottom edge, with sparkles. | no | reaction chip pop, bubble, scroll, particle effect |
| 20 | 549 | 9.15 | 598 | 50 | The particle effect finishes (falling thumbs fade, some stay until ~f610). | no | particles |
| 21 | 599 | 9.98 | 626 | 28 | **Loop wrap scroll.** The whole message list scrolls up about one screen, eased in and out. Below the 👍 bubble come another "Today" pill, the photo and the sticker, and the frame settles exactly on the start layout. This is a composited "history repeats" scroll, not a real app state. | no | entire list |
| 22 | 627 | 10.45 | 659 | 33 | Hold on the start layout until the loop point. | no | sticker |

### Android
| # | start f | time (s) | end f | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 59 | 60 | Hold on the start state. Subtitle crossfade "online" → "))) recording voice" at f8–16. | no | sticker, subtitle |
| 2 | 60 | 1.00 | 75 | 16 | An incoming voice message (0:06 •, 10:30, →A) slides up; first visible at f62–64; the list scrolls. | no | scroll, bubble |
| 3 | ~69 | 1.15 | ~120 | ~51 | The 3D "→A" glyph grows out of the button, spins and shrinks back (same overlay as iOS). It is not yet visible at f66 and is already large at f72. | no | 3D glyph |
| 4 | ~118 | 1.97 | ~150 | ~32 | A tap on the "→A" of the incoming voice bubble. | **yes**: lilac ring on the →A | ring |
| 5 | ~150 | 2.50 | ~194 | ~44 | Progress arc around the button and waveform shimmer. Subtitle "recording voice" → "online" at f164–174. | no | arc, shimmer, subtitle |
| 6 | 195 | 3.25 | 209 | 15 | Expansion with "Get some hot ones and something less spicy for my parents."; →A becomes "^". | no | bubble, text, icon, scroll |
| 7 | 210 | 3.50 | 224 | 15 | hold | no | sticker |
| 8 | 225 | 3.75 | 239 | 15 | An incoming round video (0:08 •, mute, →A, 10:30) appears and the list scrolls. Video plays muted (duplicated frame every 5th frame) until ~f300. | no | scroll, video |
| 9 | ~250 | 4.17 | ~285 | ~35 | A tap on the round video's →A. | **yes**: lilac ring on the →A badge | ring |
| 10 | ~285 | 4.75 | ~299 | ~14 | Progress arc around the video's →A. | no | arc |
| 11 | 300 | 5.00 | 314 | 15 | The round video collapses into a bubble with a mini round thumbnail and the transcript "Maybe a fiery cherry or a barbecue burner. I don't know actually, you're the expert on sauces." (wraps as "…or a / barbecue burner. I don't / know actually, you're the / expert on sauces."). At the same time the mic is pressed and the recording panel appears: pink dot, timer (crossfading over "Message" at f306, unreadable; "0:01" by f312), "‹ Slide to cancel", a big purple mic circle with layered pulsing waves, and a white lock pill (🔒 only). | no tap indicator for the mic hold | morph, panel, scroll |
| 12 | 315 | 5.25 | 388 | 74 | Recording. The timer shows 0:01 (already at f313) → 0:02 at ~f354 with a rolling-digit animation. The dot blinks. | no | timer, dot, mic waves |
| 13 | 389 | 6.48 | 410 | 22 | Release / send. The mic circle moves into a new outgoing voice bubble (pink-lilac bubble, **magenta play button**, 0:03 •, 10:30 ✓✓, →A) and the panel returns to "Message". The waveform shows complete at once; there is no draw-in as on iOS. | no | circle flight, bubble, panel, scroll |
| 14 | ~418 | 6.97 | ~450 | ~32 | A tap on the outgoing →A. | **yes**: a ring, pink-tinted over the outgoing bubble | ring |
| 15 | ~444 | 7.40 | ~499 | ~55 | Progress arc around the outgoing →A (near-static hold, motion 0.1–0.5; the sticker pauses at f~475–488 and resumes at f489, a small onset that is not a new beat). | no | arc |
| 16 | 500 | 8.33 | 513 | 14 | Expansion with "Is sweet sriracha ok?"; →A becomes "^". | no | bubble, text, icon |
| 17 | 514 | 8.57 | 539 | 26 | Hold (motion 0.1–0.3). | no | — |
| 18 | 540 | 9.00 | 553 | 14 | 👍 reaction chip (👍 + Lane's mini avatar) pops under the text, the bubble grows, and the mixed-skin-tone thumbs-up particle effect bursts. | no | chip, bubble, particles |
| 19 | 554 | 9.23 | 599 | 46 | Particles fall and fade (until ~f610). | no | particles |
| 20 | 600 | 10.00 | 626 | 27 | Loop wrap scroll up to the start layout ("Today", photo, sticker). | no | entire list |
| 21 | 627 | 10.45 | 659 | 33 | Hold on the start layout. | no | sticker |

## 4. Screens & UI

There is one screen in both clips: a private chat with Lane Mccarthy. The elements below are listed in order of appearance.

- **iOS nav bar:** back chevron "<" with a violet unread badge "2"; centred title "Lane Mccarthy" + violet Premium star; subtitle "online" / "))) recording" (animated sound-wave icon + text); round avatar on the right.
- **Android toolbar:** white back arrow ←; avatar; title "Lane Mccarthy" + light star; subtitle "online" / "))) recording voice"; phone (call) icon; overflow ⋮.
- **Chat elements:** date pill "Today"; outgoing photo-with-caption bubble (read ✓✓); incoming animated sticker (no bubble); incoming voice bubble (play button, waveform, duration + unread dot, transcribe button "→A", time); expanded state (transcript text, chevron "^"); incoming round video (circle with "0:08 •" pill, mute icon, "→A" badge, time); collapsed video-transcript bubble (mini round thumbnail with play icon, waveform, "0:08", "^", text, time); outgoing voice bubble (play, waveform, "0:03 •", →A, time, ✓✓); expanded outgoing bubble; reaction chip (👍 + reactor avatar).
- **Input panel, iOS:** paperclip; rounded field "Message" with a sticker/emoji icon inside on the right; mic.
- **Input panel, Android:** sticker/emoji face icon; "Message"; paperclip; mic.
- **Recording panel:** iOS: red dot + timer, "‹ Slide to cancel", big violet mic circle, lock pill with a "^" arrow. Android: pink/red dot + timer, "‹ Slide to cancel", violet mic circle with wave layers, white lock pill.
- **No** keyboards, menus or sheets appear.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome (system) | status bar, left | iOS |
| 2 | ui chrome (unread counter) | badge on the back button | iOS |
| Lane Mccarthy | content (contact name) | nav title | both |
| online | ui | nav subtitle (f0–~12, ~170–659) | both |
| recording | ui | nav subtitle with a sound-wave icon (~f12–~170) | iOS |
| recording voice | ui | toolbar subtitle with a sound-wave icon (~f12–~170) | Android |
| Today | ui (date header) | date pill above the photo | both |
| Oh my god, look at this selection of hot sauces! | content (outgoing caption) | photo bubble; line break after "selection" | both |
| 9:40 | content/ui timestamp | photo bubble time + ✓✓ | iOS |
| 10:30 | timestamp | every message time | Android |
| 9:41 | timestamp | voice, video and outgoing message times | iOS |
| wow / super / yippee | content (text baked into the sticker art) | animated duck sticker | both |
| 0:06 | ui (duration) | incoming voice bubble (followed by an unread dot "•" before transcription) | both |
| →A | ui icon (transcribe glyph) | transcribe button / 3D overlay | both |
| Get some hot ones and something less spicy for my parents. | content (transcript of incoming voice) | expanded voice bubble; wraps after "something" | both |
| 0:08 | ui (duration) | round video pill "0:08 •" and the collapsed video bubble "0:08" | both |
| Maybe a fiery cherry or a barbecue burner. I don't know actually, you're the expert on sauces. | content (transcript of round video) | collapsed video bubble. iOS wraps "…or a / barbecue burner. I don't know / actually, you're the expert on / sauces." Android wraps "…or a / barbecue burner. I don't / know actually, you're the / expert on sauces." | both |
| Message | ui (input placeholder) | input field | both |
| 0:00 | ui (recording timer) | recording panel, f~301–326 | iOS |
| 0:01 | ui | recording panel (iOS ~f327–389; Android f≤313–~353) | both |
| 0:02 | ui | recording panel (iOS ~f390; Android ~f354–389) | both |
| Slide to cancel | ui | recording panel, preceded by a "‹" chevron | both |
| 0:03 | ui (duration) | outgoing voice bubble ("0:03 •", then "0:03") | both |
| Is sweet sriracha ok? | content (transcript of outgoing voice) | expanded outgoing bubble | both |
| 👍 | content (reaction) | reaction chip + particle effect | both |
| (price tags on the shelves, e.g. "28.50", "42.00", tiny) | content baked into the photo | photo | both |

## 5. Assets

| asset | type | description | animated | where used | platform | origin |
|---|---|---|---|---|---|---|
| Lane Mccarthy avatar | avatar | photo of a young blonde woman smiling, light-pink top, outdoor green/bright background | no | nav avatar (iOS right, Android left); mini avatar in the reaction chip | both | custom content |
| Hot-sauce shelf picture | photo | vector illustration of four supermarket shelves of sauces/jars/bottles (red "SAUCE" bottles, juice cartons, yellow packs) with red price tags; landscape, about 500×305 px at 720 px frame width (~1.64:1) | no | outgoing photo message with caption | both | custom content (stock-style illustration) |
| Duck wizard sticker | sticker (animated, TGS/Lottie-like) | yellow duck in a blue-brimmed purple wizard hat waving a star wand. Speech bubbles cycle "wow" → "super" → "yippee", plus small voice-message (play + waveform) bubble icons. Cycle ≈ 3 s. | yes | incoming sticker (no bubble), bottom-left at the start | both | **unknown**: looks like a custom promo sticker themed on voice-to-text (not identified as a bundled Telegram set). Contains English text in the art. |
| Round video note | video | ~8 s selfie round video: young woman with light-brown wavy hair, beige coat over a white/navy Fair-Isle knit sweater, waving/gesturing, seaside promenade with railings and lamp posts, overcast sky | yes (plays muted) | incoming round video message; later its mini thumbnail | both | custom content |
| Incoming voice audio | audio/voice | 0:06 voice note (waveform only visible) | n/a | incoming voice bubble | both | custom content (needs a waveform; transcript is seeded) |
| Outgoing voice | audio/voice | 0:03 recorded voice note | n/a | outgoing bubble | both | produced by the scripted recording or seeded |
| Wallpaper | wallpaper | Telegram pattern wallpaper of line-art doodles (hearts, "LOVE", cats, bunnies, bears, swans, cherries, gifts, birdhouse, rainbow) over a gradient: purple (left/top-left) → pink → peach (right) | no (gradient static) | chat background | both | Telegram's own pattern wallpaper (exact pattern slug and colours unknown; must be matched) |
| 👍 reaction + effect | animated emoji / reaction | thumbs-up reaction chip; effect bursts many 👍 in all skin tones with sparkles | yes | reaction on the outgoing bubble | both | Telegram's bundled reaction (server-provided available reaction; must be cached offline) |
| 3D "→A" glyph | other (motion graphic) | lilac extruded 3D "→A" glyph that spins | yes | over the first →A button, f72–128 | both | **post-production overlay**, not in the app |
| Tap ring | icon/overlay | translucent lilac ring (~260 px diameter at start) contracting onto the target | yes | 3 taps | both | post-production or demo tap overlay |
| Premium star | icon | violet (iOS) / light-grey-white (Android) star after the name | no | header | both | Telegram bundled |
| Transcribe icons | icon | "→A" button, progress arc, "^" collapse chevron | yes (morph) | voice/video bubbles | both | Telegram bundled |
| Recording UI icons | icon | mic, lock, red dot | yes | recording panel | both | Telegram bundled |
| Status bar glyphs | icon | signal, Wi-Fi, battery | no | iOS status bar (Android: missing) | iOS | system |

## 6. Loop

- The seam is 3.62 on iOS and 3.36 on Android, so neither clip loops perfectly. Comparing `first.png` and `last.png`, the whole layout matches: header "online", "Today" pill, photo, caption, sticker position, input bar. **Only the sticker frame differs.** At f0 it shows a big "wow" bubble with the wand raised; at f659 it shows "wow" with a different wand/star position. The ~3 s sticker cycle does not divide the 11 s clip, and the motion grid shows a constant ~1.1 diff at the seam.
- The scenario returns to its start through the scripted "wrap scroll" at f599–626: the list scrolls up one screen onto a copy of the start state.
- **What must hold for a perfect loop in the remake:**
  1. The final frame is the start frame minus one step: same scroll offset, header "online", empty input, no recording panel, no particles.
  2. The sticker animation phase at frame 659 must be the frame just before its phase at f0. Two ways to get there: make the clip length an integer multiple of the sticker cycle (e.g. a 3.0 s sticker at 60 fps → 11.0 s needs 660 frames = 3.667 cycles, which does not work; drive the sticker frame index from the global clip frame instead, `stickerFrame = (clipFrame * N / 660) mod N`, or restart the sticker in the demo so it lands seamlessly), or freeze or crossfade the sticker over the last ~10 frames.
  3. The round video and particles must be finished (they are).
  4. Design the end so the wrap is honest. Either (a) keep the composited wrap: after the reaction, the chat scrolls to a new "Today" block that repeats the photo and sticker, rendered in-app by seeding a second copy of the photo+sticker messages below and then resetting the scroll offset invisibly at the loop point; or (b) end by scrolling the real list back to the top, where the start state already sits. Option (b) then needs the transcribed/expanded messages to sit **below** the visible start area, so the start state must not contain them on screen. That is true here, because the start shows only the photo and the sticker.
- The header subtitle must be "online" at both ends. In the original, "recording" runs only from f12 to f170.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| status bar | "9:41", signal, Wi-Fi, battery | **none**: an empty purple strip |
| header | light bar, "<" + badge "2", centred title, avatar right | purple toolbar, ←, avatar left, title left-aligned, call icon + ⋮ |
| typing status text | "recording" | "recording voice" |
| timestamps | photo 9:40; all others 9:41 | all 10:30 |
| voice arrival | f59–83 (25 f) | f60–75 (16 f) |
| 3D glyph | ~f76–128 | ~f69–120 |
| first tap ring | ~f112–150 | ~f118–150 |
| 1st expansion | f194–215 | f195–209 |
| video arrival | f224–250 | f225–239 |
| video tap ring | ~f246–282 | ~f250–285 |
| video collapse + recording start | f299–322; timer starts at 0:00 | f300–314; timer already 0:01 at f313 |
| timer ticks | 0:01 @ ~327, 0:02 @ ~390 | 0:02 @ ~354 (rolling digit) |
| lock pill | lock + "^" arrow | lock only |
| send | f389–411; outgoing waveform draws in ~f405–432 | f389–410; waveform full at once |
| outgoing bubble | lilac bubble, violet play button | pink-lilac bubble, **magenta** play button, pink ticks |
| outgoing tap ring | ~f418–458 (lilac) | ~f418–450 (pink-tinted) |
| 2nd expansion | f499–516 | f500–513 |
| reaction | f529–548 | f540–553 (11 f later) |
| wrap scroll | f599–626 | f600–626 |
| video transcript wrapping | 4 lines ("…I don't know / actually, you're the expert on / sauces.") | 4 lines ("…I don't / know actually, you're the / expert on sauces.") |
| input bar | paperclip left, sticker icon inside the field, mic | sticker face left, paperclip + mic right |
| height | 1080 | 1074 |

The content, wording, order and total length (660 f) are otherwise identical.

## 8. Old-design elements

- **iOS (circa 2022, iOS 15/16-era Telegram):** opaque, flat, light nav bar with a hairline; the unread badge sits next to the back chevron; the input panel is an opaque bar with a capsule field and a separate paperclip/mic. The current telegram-ios-master likely uses the newer glass/blurred floating bars (iOS 26 "Liquid Glass" style: rounded glass input capsule, glass nav buttons). **Verify in the current build.** Bubble tails and corner radii, the voice-bubble layout (the transcribe button is a rounded-square chip right of the waveform), the progress-arc look, the recording-panel style (red dot, "‹ Slide to cancel", lock pill with arrow) and the reaction-chip style are all likely to differ in the current design (unknown specifics). The status bar has no Dynamic Island cutout region drawn; the frame was probably recorded on a notch-era device.
- **Android (circa 2022):** a solid coloured toolbar from a custom purple theme, with no status bar rendered. The input bar has an emoji/sticker face icon on the left. The current tmessages-beta-private design (2024–2026) has a new chat header, input field and bubble/voice-message layout, and possibly a new recording UI (unknown; verify). The dark-magenta outgoing play button comes from a custom theme colour.
- **Both:** the 3D spinning glyph and the tap ring are post-production. The transcribe icon "→A" may differ in current builds. Premium star rendering may differ (current apps may show an emoji status instead of a star). Fonts are SF Pro (iOS) and Roboto (Android); unchanged as far as can be told.

## 9. Demo-mode requirements

- **Account:** the user is Premium (transcription is unlimited, with no trial counter). The peer "Lane Mccarthy" is Premium (star badge), online, with the avatar photo.
- **Chat seed (top to bottom):** date "Today"; outgoing photo (hot-sauce shelves) with caption "Oh my god, look at this selection of hot sauces!" at 9:40, read; incoming duck animated sticker at 9:40/9:41. The following arrive by scripted "incoming" events (or are pre-seeded off-screen and revealed): incoming voice 0:06 at 9:41 with waveform and a **pre-seeded transcript** "Get some hot ones and something less spicy for my parents."; incoming round video 0:08 at 9:41 with transcript "Maybe a fiery cherry or a barbecue burner. I don't know actually, you're the expert on sauces."; outgoing voice 0:03 with transcript "Is sweet sriracha ok?"; incoming 👍 reaction from Lane.
- **Unread badge** "2" on the iOS back button (another chat with 2 unread, or a seeded counter).
- **Wallpaper:** the pink-purple-peach gradient doodle pattern set for this chat or globally. Theme: iOS Day with a violet accent; Android a purple-toolbar theme with pink outgoing accents, or the current-design equivalent.
- **Offline functionality:** transcription must resolve locally (bypass the server `transcribeAudio`: show the loading arc for a scripted ~1 s, then return the seeded text). Round video autoplay muted from a local file. Voice recording UI without a real microphone (simulate the recorder state and timer) and a fake send that creates an outgoing voice message with a seeded waveform. The reaction must render with its effect animation from local cache; the 👍 effect file and available-reactions list must be bundled or cached. Typing-status "recording voice" event injected locally. Premium gates (transcription allowed, reactions) satisfied without server config.
- **Scripted interactions (iOS frames; Android in §3):**
  1. f8: peer status → recording.
  2. f59: incoming voice arrives.
  3. ~f112: tap on →A.
  4. ~f132: loader for ~1 s.
  5. f164: status → online.
  6. f194: expand.
  7. f224: incoming round video.
  8. ~f246: tap on the video →A.
  9. ~f278: loader.
  10. f299: video collapses to transcript; f301: long-press the mic (hold).
  11. Hold 88 frames (timer 0:00 → 0:02).
  12. f389: release → send.
  13. ~f418: tap on the outgoing →A.
  14. ~f446: loader.
  15. f499: expand.
  16. f529: incoming 👍 reaction.
  17. f599: scroll to the start state.
  18. f627–659: hold.
- **Tap indicators** are required at the three →A taps, and should also be added for the mic long-press, which the original does not show.

## 10. Localization

- **UI strings** (from the language pack):
  - "online"; "recording" (iOS) / "recording voice" (Android) typing status
  - "Today"
  - "Message" (input placeholder)
  - "Slide to cancel"
  - durations "0:06", "0:08", "0:03" and timers "0:00", "0:01", "0:02" (number formatting)
  - times "9:40", "9:41", "10:30" (time format, 12/24 h per locale)
  - the unread count "2"
- **Content strings** (need a translation per language):
  - contact name "Lane Mccarthy" (localized name per language)
  - caption "Oh my god, look at this selection of hot sauces!"
  - transcript 1 "Get some hot ones and something less spicy for my parents."
  - transcript 2 "Maybe a fiery cherry or a barbecue burner. I don't know actually, you're the expert on sauces."
  - transcript 3 "Is sweet sriracha ok?"
- **Assets with baked-in text:**
  - the sticker shows English "wow", "super" and "yippee". It needs a localized sticker per language or a text-free replacement.
  - the photo contains tiny price tags (numbers only, acceptable).
  - the round video is a person speaking English; it is shown muted, so only the transcript needs translating. The video can stay the same, but lip movement will not match the translated text.
- **Length risks:**
  - transcript 2 is 4 lines in English. Longer languages (de, ru, uk, pt, es, fr) may wrap to 5–6 lines, which increases bubble height, the scroll distances at f299, f389, f499 and f529, and the wrap-scroll distance. Keep a fixed scroll distance per beat, or let the list layout drive it but keep the beat timings.
  - "recording voice" is longer in some languages and may truncate in the header.
  - "Slide to cancel" may truncate.
  - Name length changes the header layout.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

**What was checked**
- **ffprobe:** iOS 720×1080, Android 720×1074; both 60/1 fps, 11.000 s, 660 frames. Matches §2.
- **Seam:** iOS 3.62421, Android 3.3644. Matches §2 and §6.
- **Motion onsets:** I applied the strict rule (above 0.3 after at least 10 frames at or below 0.3). It fires only at iOS f489 and Android f489 and f539, because the sticker and the round video keep the baseline above 0.3 almost everywhere. Android f539 is the reaction (row 18, f540). f489 on both platforms is the sticker resuming after a pause in its animation, inside the progress-arc row (iOS row 16, Android row 15). I also checked relative onsets (a jump from the 0.5–1.4 baseline to more than 3), frame by frame:
  - iOS: 60, ~76 (glyph), 195, 225, 300, 390, 500, 530, 600.
  - Android: 61, ~69 (glyph), 196, 226, 301, 390, 501, 541, 601.
  Every one falls within ±2 frames of a timeline row. The tap-ring and loader rows cause no luma onset, so I confirmed them on the contact sheets instead:
  - iOS rings: large at f120, f252 and f432.
  - Android rings: large at f120, f252 and f420–432.
  - Arcs: visible at f144–180, f276 and f456–492.
  The hold rows (iOS 7 and 18, Android 7 and 17) have no motion beyond the sticker, as they should.
- **Strings:** I compared native frames f0, f78, f252, f318, f396, f420, f516, f540 and f612 (iOS) and f0, f48, f66, f72, f306, f312, f360, f546 (Android) with the §4 table, verbatim. These all matched:
  - the name, "online", "recording" (iOS) and "recording voice" (Android)
  - "Today", the caption, "9:40" and "9:41" (iOS), "10:30" (Android)
  - "0:06 •", "0:08 •", "0:03 •"
  - all three transcripts, including the line breaks of transcript 2 on each platform
  - "Message", "Slide to cancel", timers 0:00 (iOS), 0:01 and 0:02
  - wow / super / yippee
- **Region and status bar:** iOS is the top of the screen with a 9:41 status bar (signal, Wi-Fi, battery). Android is the top of the screen with an empty purple strip of about 55 px and no status bar. Both are in light theme. Confirmed.
- **Assets:** I found nothing missing from §5. The avatar, photo, duck sticker, round video (and its mini thumbnail), wallpaper, 👍 reaction and effect, 3D glyph, tap ring and the bundled icons are all listed. One more bundled icon worth noting is the muted-speaker icon on the round video, which is covered by "Transcribe icons / bundled UI".
- **iOS vs Android (§7):** spot-checked and confirmed:
  - header layout, and "recording" vs "recording voice"
  - timestamps
  - lock pill: lock + "^" on iOS, lock only on Android
  - magenta play button and pink ticks on the Android outgoing bubble
  - transcript-2 wrapping
  - the 11-frame-later reaction on Android (no chip at f540, chip at f546)
  - input bar layout

**What was wrong and what was corrected**
1. **Android 3D glyph onset:** it was ~f72. The glyph is already large at f72 and absent at f66, so it is now ~f69 (§3 Android row 3, §7).
2. **Particle effect description (iOS row 19):** it said the effect falls "below the bubble". The thumbs actually burst out of the reaction chip, cover the lower half of the bubble, then fall past its edge. Reworded.
3. **Unexplained small onset at f489 (both platforms):** now explained in iOS row 16 and Android row 15 as the sticker resuming after a pause. It is not a beat.
4. **Android row 11:** the recording-panel timer crossfades over "Message" at f306 and cannot be read there; "0:01" shows by f312. I added this. Whether "0:00" was ever shown on Android cannot be determined.

No other errors were found. Beat frames, strings, sizes, seam values and the loop analysis are correct.


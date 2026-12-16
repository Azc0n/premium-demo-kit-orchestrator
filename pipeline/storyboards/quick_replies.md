# quick_replies — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/quick_replies.mp4` and `premium_promo_videos/android/quick_replies.mp4`, each 720×1070 px, 60 fps, 600 frames (0–599), 10.000 s.
All frame numbers are SOURCE frame indices. motion.csv line k = frame k vs frame k−1.

## 1. Summary

The clip shows Telegram Business **Quick Replies**. The user is a café/restaurant business account chatting with a customer, "Evelyn" (a Premium user, star badge, online). The chat shows earlier Q&A (hours, menu PDF), and the last incoming question is "Do I need to make a reservation?". The user types "/" in the input field, and a panel of saved quick-reply shortcuts slides up (/menu, /hours, /special, /reservation…). The panel then expands to show all 9 shortcuts. The user types "reservation" to filter the list down to one match and taps it. The canned text reply is sent at once. Evelyn asks "Thanks! Do you have any specials?". The user types "/" again and taps /special, and a photo + caption message (gnocchi, $16.50) is sent at once. Finally the chat scrolls up into a duplicate of the opening state so the clip loops. Takeaways for the viewer: typing "/" brings up saved replies, a reply can be filtered by name, one tap sends a full message (text, or media with a caption), and some replies hold several messages ("+7 MORE").

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 10.000 s |
| frame count | 600 |
| fps | 60 |
| region | TOP of the screen (status bar → nav bar → chat → input bar). The keyboard would be below the crop (cursor is in the field the whole time) and is never visible. Placement fact CONFIRMED. |
| status bar | visible, about 0–100 px: "9:41" at left, cellular (4 bars), Wi‑Fi, full battery at right. Black text on a light bar. During the full-sheet state (≈ frames 120–190) the area turns black and the status bar text turns white. |
| theme | light (Day, default green pattern wallpaper) |
| seam (first vs last) | 1.42786 |
| loop clean | no, strictly (seam > 0.5). Visually it matches: same layout, the difference image shows no structure, and the residual is uniform noise of MAD ≈1.6 from encoding/scroll resampling. Frame 599 is still decelerating (diff vs 598 = 0.89). |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 10.000 s |
| frame count | 600 |
| fps | 60 |
| region | TOP of the screen (status-bar band → action bar → chat → input bar). Keyboard not visible (below the crop). Placement fact CONFIRMED. |
| status bar | NOT visible as a status bar. There is an empty band about 0–48 px in the action-bar blue (#5b8fbf-ish) with no time and no icons. While the panel is fully expanded, the band stays and is slightly darker. |
| theme | light (default blue action bar, default green pattern wallpaper) |
| seam (first vs last) | 1.37029 |
| loop clean | no, strictly (seam > 0.5). Visually it matches (same as iOS: uniform noise, no structural difference). |

## 3. Timeline

Wave emoji: the 👋 animated emoji waves continuously from frame ~2 to frame ~111, a full wave every ~22 frames (sticker-region diff dips at 16, 28, 39, 50, 61, 72, 83, 94, 106). It is then hidden by the expanding panel. After it reappears at ~201 it is STATIC (no further animation) until the end. The text cursor blinks whenever the field is focused (visible in frame 0 and frame 599).

### iOS
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 30 | 31 | Static hold. Chat with Evelyn, empty input "Message" with cursor. Visible: Today chip, 👋, "Hi, what are your hours today?", "We are open from 11 AM to 8 PM every day", "Can I see the menu?", menu.pdf bubble, "Do I need to make a reservation?" | no | 👋 waving; cursor blink |
| 2 | 31 | 0.517 | 58 | 28 | "/" typed. "/" crossfades in over the placeholder (31–36). Mic crossfades to a blue round Send button (arrow up). The sticker icon in the field becomes a smiley (emoji) icon. The quick-reply panel slides up from the input bar with a spring (main move 31–43, small rebound 44–58) to a half-height state: "Edit Quick Replies" header + rows /menu, /hours, /special, top of /reservation. The chat is covered from below the "Hi, what are your hours today?" bubble | no | panel (spring slide), input contents, send/mic, field icon, 👋 |
| 3 | 59 | 0.983 | 89 | 31 | Hold, panel half-open | no | 👋 waving; cursor |
| 4 | 90 | 1.500 | 149 | 60 | Panel expands to a full-height sheet (ease-in-out, peak ≈ frame 122). The chat screen recedes behind it like an iOS page sheet: it scales down, gets rounded top corners, dims, and leaves a black area behind the status bar, where the status bar turns white. The sheet top settles at about y=120 px, header "Edit Quick Replies" at y≈160. The list scrolls inside so it ends showing a sliver of /hours, then /special, /reservation, /favorites, /allergies (+7 MORE), /payment, /takeout (+3 MORE), /feedback. No touch indicator visible | no | sheet height, list offset, receding chat card (scale/corner/dim), status bar colour |
| 5 | 150 | 2.500 | 161 | 12 | Hold, full list, "/" + cursor | no | cursor |
| 6 | 162 | 2.700 | 182 | 21 | Typing "reservation", one character every 2 frames: r@162, e@164, s@166, e@168, r@170, v@172, a@174, t@176, i@178, o@180, n@182. The field reads "/reservation" | no | input text, cursor |
| 7 | 180 | 3.000 | 204 | 25 | (overlaps #6) The list filters to the single match. The sheet collapses back down to header + one row "/reservation …" sitting above the input bar. The chat card returns to full screen and the status bar is light again. Tail settles by ~209 | no | panel height, chat card scale/corners, status bar |
| 8 | 205 | 3.417 | 277 | 73 | Hold: field "/reservation", one suggestion row visible; chat shows Today … menu.pdf (top part) | no | cursor |
| 9 | 278 | 4.633 | 299 | 22 | Tap ring fades in (≈278–284) as a large pale-blue translucent ring, outer Ø ≈340 px, centred ≈(360, 940) px on the /reservation row. It holds, then contracts ("press") ≈292–299 | yes, ring on the /reservation row (centre of row) | ring opacity/scale |
| 10 | 300 | 5.000 | 319 | 20 | Tap fires: the panel slides down and disappears. Field clears to "Message" and Send turns back into the mic; the smiley turns back into the sticker icon. The outgoing bubble "We don’t take reservations – all tables are first come, first served." (9:41 ✓✓) appears at the bottom and the chat scrolls up by its height. The ring shrinks, then expands and fades out (≈304–320) | yes (release/fade of the same ring) | panel, chat scroll, new bubble, input, ring |
| 11 | 320 | 5.333 | 340 | 21 | Hold | no | cursor |
| 12 | 341 | 5.683 | 359 | 19 | Incoming bubble "Thanks! Do you have any specials?" (9:41) appears at the bottom and the chat scrolls up by one bubble height (ease-out) | no | chat scroll, new bubble |
| 13 | 360 | 6.000 | 380 | 21 | Hold (👋 partly cut at top, static) | no | cursor |
| 14 | 381 | 6.350 | 409 | 29 | "/" typed again (crossfade 381–386, mic → Send). The panel springs up to the same half-height state as #2 (main 381–395, rebound 396–409): header + /menu, /hours, /special, top of /reservation | no | panel, input contents, send/mic, field icon |
| 15 | 410 | 6.833 | 427 | 18 | Hold, panel half-open | no | cursor |
| 16 | 428 | 7.133 | 449 | 22 | Tap ring fades in (≈428–434) on the /special row, left part near the thumbnail, centre ≈(165, 870) px (the ring spans x≈0–330). It holds, then contracts ≈444–449 | yes, ring on the /special row (thumbnail/left side) | ring |
| 17 | 450 | 7.500 | 479 | 30 | Tap fires: the panel slides down/fades. The new photo bubble cross-dissolves in, semi-transparent over the fading panel for the first ~10 frames (looks like a post-production dissolve). The photo message is sent: a bubble with the gnocchi photo + caption "This week’s special is gnocchi al pomodoro with fresh mozzarella, for $16.50" (9:41 ✓✓). The photo is blurred at first (≈450–462) and sharpens by ≈470. The chat scrolls up so "Do I need to make a reservation?" ends at the top. Field "Message", mic back. The ring expands/fades out by ≈466 | yes (release/fade) | panel, chat scroll, new media bubble, photo blur→sharp, input, ring |
| 18 | 480 | 8.000 | 560 | 81 | Hold on the result: "Do I need to make a reservation?", reservation reply, "Thanks! Do you have any specials?", gnocchi photo message | no | cursor blink only |
| 19 | 561 | 9.350 | 599 | 39 | Loop scroll: the chat content moves UP by ≈780 px (accelerates 561–570, near-constant 570–588, decelerates to 599). Below the gnocchi message a duplicate "Today" chip + 👋 (static) + the opening conversation scroll in. They land exactly where they are in frame 0 | no | whole message list (wallpaper fixed) |

### Android
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 31 | 32 | Static hold. Chat with Evelyn, input "Message" with cursor, same messages as iOS (times 10:30) | no | 👋 waving; cursor |
| 2 | 32 | 0.533 | 58 | 27 | "/" typed (crossfade). The attach and mic icons fade out and NO send button appears (right side of the field is empty). The panel slides up with a spring (main 32–43, rebound 45–58) to half height: rows /menu, /hours, /special, top of /reservation. There is NO header row | no | panel, input, attach/mic fade, 👋 |
| 3 | 59 | 0.983 | 90 | 32 | Hold, panel half-open | no | 👋; cursor |
| 4 | 91 | 1.517 | 149 | 59 | Panel expands upward over the action bar, up to the status-bar band (sheet top ≈ y 65 px, rounded top corners). The band and the visible header are dimmed. The list scrolls inside to show a sliver of /menu ("Here’s our latest menu"), /hours, /special, /reservation, /favorites, /allergies (+ 7 more), /payment, /takeout (+3 more), /feedback. No touch indicator | no | panel height, list offset, dim |
| 5 | 150 | 2.500 | 161 | 12 | Hold full list | no | cursor |
| 6 | 162 | 2.700 | 182 | 21 | Typing "reservation", 1 char / 2 frames (r@162 … n@182) | no | text, cursor |
| 7 | 180 | 3.000 | 201 | 22 | List filters to one row. The panel collapses to a single row "/reservation …" above the input (no header); tail to ~209 | no | panel height |
| 8 | 202 | 3.367 | 277 | 76 | Hold, "/reservation" | no | cursor |
| 9 | 278 | 4.633 | 299 | 22 | Ring fades in (≈278–284) on the /reservation row, centre ≈(360, 940), holds, then contracts ≈292–299 (motion onset at 292) | yes, /reservation row | ring |
| 10 | 300 | 5.000 | 319 | 20 | Panel dismisses. The reply bubble is sent (10:30 ✓✓) and the chat scrolls up. The field clears, attach + mic return. The ring expands/fades | yes (release) | panel, scroll, bubble, input, ring |
| 11 | 320 | 5.333 | 340 | 21 | Hold | no | cursor |
| 12 | 341 | 5.683 | 359 | 19 | Incoming "Thanks! Do you have any specials?" (10:30), chat scrolls up | no | scroll, bubble |
| 13 | 360 | 6.000 | 382 | 23 | Hold | no | cursor |
| 14 | 383 | 6.383 | 409 | 27 | "/" typed, panel springs to half height (main 383–395, rebound 397–409) | no | panel, input |
| 15 | 410 | 6.833 | 427 | 18 | Hold | no | cursor |
| 16 | 428 | 7.133 | 449 | 22 | Ring fades in (≈429–434) on the /special row (left part, centre ≈(165, 870)), holds, then contracts ≈442–449 (motion onset at 442) | yes, /special row | ring |
| 17 | 450 | 7.500 | 479 | 30 | Panel dismisses. Photo + caption message sent (blurred → sharp ≈450–470), chat scrolls; ring fades | yes (release) | panel, scroll, bubble, photo, ring |
| 18 | 480 | 8.000 | 560 | 81 | Hold on the result (BOTTOM of the menu.pdf bubble — its caption line "Here’s our latest menu" + 10:30 ✓✓ — cut under the action bar, "Do I need…", reply, "Thanks!…", gnocchi photo) | no | cursor |
| 19 | 561 | 9.350 | 599 | 39 | Loop scroll up ≈780 px into a duplicate "Today" + 👋 + opening conversation, landing on frame 0 | no | message list |

## 4. Screens & UI

Screens in order (both platforms): (A) private chat with Evelyn, input empty → (B) same chat with the quick-reply suggestion panel at half height → (C) panel expanded full height (iOS: sheet over a receded chat card; Android: panel covering the action bar) → (D) panel filtered to one row → (A') chat after send → (B) panel again → (A'') chat with the photo reply → loop scroll back to (A).

UI elements:
- iOS nav bar: "< Back" (blue chevron + text), centred title "Evelyn" + blue Premium star, subtitle "online" (blue), Evelyn's round avatar at right.
- Android action bar: white back arrow, round avatar, "Evelyn" + light star badge, "online", phone icon, ⋮ menu icon; blue background.
- Chat: date chip "Today", big animated 👋, incoming white bubbles with tails at left, outgoing light-green bubbles with tails at right, time + double check marks (green on iOS, grey-green on Android).
- File bubble: square rounded thumbnail + "menu.pdf" (green) + "1.2 MB" + caption + time.
- Photo bubble: photo on top, caption below, time + ✓✓.
- Input bar iOS empty: paperclip (attach), rounded field "Message" with sticker icon at right inside the field, microphone. With text: smiley (emoji) icon inside the field, blue circular Send button with up arrow.
- Input bar Android empty: smiley at left, "Message", paperclip, microphone. With text: only the smiley and text; attach/mic hidden; no send button visible.
- Quick-reply panel rows: 40×40-px-ish thumbnail at left (media thumbnail, or the business account's own avatar), shortcut in bold (the leading "/" in the accent blue, the name in black, e.g. "/menu"; the whole shortcut turns blue when it is the single filtered match), then the first message text in grey, wrapped to 2 lines with an ellipsis. A grey pill "+N MORE" / "+N more" marks multi-message replies. Separators between rows.
- iOS only: panel header row "Edit Quick Replies" (blue, centred).

### Strings (verbatim)
| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar time | iOS |
| Back | ui chrome | nav bar back button | iOS |
| Evelyn | user content | chat title | both |
| online | ui chrome | chat subtitle | both |
| Today | ui chrome | date chip (twice: start, and the duplicate in the loop scroll) | both |
| 👋 | user content | big animated emoji message (incoming; no timestamp visible) | both |
| Hi, what are your hours today? | user content | incoming bubble | both |
| We are open from 11 AM to 8 PM every day | user content | outgoing bubble (wraps "We are open from 11 AM to / 8 PM every day") | both |
| Can I see the menu? | user content | incoming bubble | both |
| menu.pdf | user content | file name in outgoing file bubble and /menu row | both |
| 1.2 MB | ui chrome (formatted size) | file bubble | both |
| Here’s our latest menu | user content | caption of the file bubble; /menu row second line | both |
| Do I need to make a reservation? | user content | incoming bubble | both |
| We don’t take reservations – all tables are first come, first served. | user content | outgoing bubble sent in beat 10; /reservation row text | both |
| Thanks! Do you have any specials? | user content | incoming bubble (beat 12) | both |
| This week’s special is gnocchi al pomodoro with fresh mozzarella, for $16.50 | user content | photo caption (beat 17); /special row text | both |
| 9:41 | ui chrome (time format) / content (value) | every message timestamp | iOS |
| 10:30 | ui chrome (time format) / content (value) | every message timestamp | Android |
| Message | ui chrome | input placeholder | both |
| / , /r … /reservation | user content (typed) | input field | both |
| Edit Quick Replies | ui chrome | panel header | iOS only |
| /menu | user content (shortcut) | panel row 1 | both |
| menu.pdf | user content | row 1 after a paperclip glyph | both |
| Here’s our latest menu | user content | row 1 line 2 | both |
| /hours | user content | row 2 | both |
| We are open from 11 AM to 8 PM every day | user content | row 2 text | both |
| /special | user content | row 3 | both |
| This week’s special is gnocchi al pomodoro with fresh mozzarella, for $16.50 | user content | row 3 text | both |
| /reservation | user content | row 4 (blue/accent when it is the filtered match) | both |
| We don’t take reservations – all tables are first come, first served. | user content | row 4 text | both |
| /favorites | user content | row 5 | both |
| Here are some of our customer favorites that keep everyone coming back... | user content | row 5 text (truncated; full text UNKNOWN) | both |
| /allergies | user content | row 6 | both |
| If you have any dietary restrictions or allergies, please let us know so... | user content | row 6 text (truncated; full text UNKNOWN) | both |
| +7 MORE | ui chrome (counter) | row 6 pill | iOS |
| + 7 more | ui chrome (counter) | row 6 pill (rendered with a visible gap after "+") | Android |
| /payment | user content | row 7 | both |
| We accept cash, credit/debit cards, and mobile payments. Let us know if you... | user content | row 7 text (truncated; full text UNKNOWN) | both |
| /takeout | user content | row 8 | both |
| Yes, we offer takeout! You can view our menu here and send us your... | user content | row 8 text (truncated; full text UNKNOWN) | both |
| +3 MORE | ui chrome | row 8 pill | iOS |
| +3 more | ui chrome | row 8 pill | Android |
| /feedback | user content | row 9 | both |
| We value your feedback! Please let us know about your experience or if there's... | user content | row 9 text (truncated; full text UNKNOWN) | both |

Notes: the apostrophes in "Here’s", "don’t" and "week’s" are typographic (’). The one in "there's" cannot be resolved at this resolution. The dash in the reservation text is an en dash "–". Wrapping differs per platform (see §7).

## 5. Assets

| type | description | animated | where used | platform | origin |
|---|---|---|---|---|---|
| avatar | Evelyn: photo of a smiling young woman with long wavy brown hair, warm bokeh lights behind (AI-photo look) | no | iOS nav bar right; Android action bar | both | custom content |
| avatar | Business account's own avatar: black circle with a white coffee cup on a saucer with steam (logo). Used as the row icon for text-only quick replies | no | panel rows /hours, /reservation, /allergies, /payment, /takeout, /feedback | both | custom content |
| photo (document thumbnail) | menu.pdf cover: dark artwork, white latte cup on a saucer, steam swirl, surrounded by dark botanical leaves (square) | no | file bubble thumbnail; /menu row thumbnail | both | custom content (the PDF itself + its thumbnail; PDF contents never shown) |
| photo | Gnocchi al pomodoro: plate of gnocchi in tomato sauce with mozzarella balls and basil, cherry tomatoes and a small bowl behind, wooden table. Landscape ≈1.28:1 | no (blur→sharp is the send/load transition) | photo bubble (beat 17); /special row thumbnail | both | custom content |
| photo | /favorites thumbnail: plated dish (stacked sandwiches/eggs‑benedict‑like with egg yolk). Only the thumbnail is seen | no | /favorites row | both | custom content |
| animated_emoji | 👋 waving hand, Telegram animated emoji (big single-emoji message, Telegram's own animated-emoji pack) | yes (waves ~0–111, static after reappearing) | first message of the chat (and its loop duplicate) | both | Telegram bundled/server animated emoji |
| wallpaper | Default Telegram light wallpaper: yellow‑green → green gradient with grey doodle pattern; fixed (does not scroll) | no | chat background | both | Telegram own |
| icon | Premium star badge next to the name (iOS solid blue; Android light/white) | no | title | both | Telegram own |
| icon | Nav/input icons: back chevron, phone, ⋮, paperclip, sticker icon, smiley, mic, blue Send arrow, read checks, paperclip glyph in the /menu row | no | chrome | both | Telegram own (old versions) |
| other | Tap indicator: large translucent pale-blue ring (outer Ø ≈340 px at 720 px width ≈ 190 pt, thick stroke), fade-in → contract → expand/fade | yes | beats 9–10, 16–17 | both | custom overlay (not app UI) |

Assets needed for the remake: Evelyn avatar (square JPG/PNG ≥ 640 px), business coffee logo avatar (square PNG ≥ 640 px), menu.pdf (a real PDF, 1.2 MB displayed, plus a square cover thumbnail ≥ 320 px), gnocchi photo (JPG ≈ 1280×1000), favorites photo (JPG, square crop usable), 👋 animated emoji (bundled TGS from Telegram's AnimatedEmojies set, must be available offline), default wallpaper (bundled).

## 6. Loop

- Seam: iOS 1.428, Android 1.370 (> 0.5, so not a perfect loop by the metric). The first/last difference image is featureless: the layout is identical and the residual is uniform encoding/scroll-resampling noise. Frame 599 still moves (diff 0.89 vs 598), but frame 1 vs 0 = 0.03, so there is a small velocity jump at the seam.
- How the original loops: it does not undo anything. In beat 19 the chat scrolls UP past the newest message into a fake copy of the opening state (a second "Today" chip, a static 👋, the 5 opening messages). That copy lands exactly where the frame‑0 layout is, with an empty input and the cursor visible. This is a composite and cannot happen in a real chat: content appears below the newest message, and the date chip repeats with the same date.
- What must equal the start state: message-list offset (Today chip at y≈221 px iOS / ≈213 px Android), the same 6 items above "Do I need to make a reservation?", input empty with placeholder, mic/attach icons shown, panel closed, nav bar identical (online), 👋 at its first animation frame (rest pose), cursor blink phase visible, status bar identical.
- Remake options: (a) recommended, matching the original: in demo mode, after the gnocchi message, append a duplicate block (date separator forced to read "Today" + 👋 + the 5 opening messages with identical layout). Scroll so the block reaches the exact frame‑0 offset, ending AT rest exactly on frame 599 (or earlier, with a hold). Frame 0 of the recording must be the same layout: begin the recording with the duplicate block already in place, or render frame 0 from the final state. Keep the 👋 frozen at frame 0 of its animation at the seam, and start its playback at frame ~2 as in the original. (b) Alternative: delete the three new messages (reservation reply, "Thanks!", photo) with the app's delete animation and scroll back. Simpler in-app, but it changes the scenario.
- The scroll must be deterministic (scripted offset animation, not a fling) so the end offset matches to the pixel. The wallpaper is fixed, so only the list must match.

## 7. iOS vs Android

- Scenario, order and timing are the same (onsets differ by ≤2 frames: "/" at 31 vs 32, expansion at 90 vs 91, second "/" at 381 vs 383, collapse end at 204 vs 201).
- Panel header: iOS has an "Edit Quick Replies" header row (blue). Android has none.
- Full expansion: iOS turns into a page-sheet look (the chat recedes as a scaled card with rounded corners over black, white status bar text). On Android the panel slides over the action bar up to the status band and dims it.
- Full-list scroll position: iOS shows a sliver of /hours, then /special…/feedback. Android shows a sliver of /menu, then /hours…/feedback (one row more).
- Counters: iOS "+7 MORE", "+3 MORE" (caps). Android "+ 7 more", "+3 more".
- Row text wrapping: /allergies iOS "…restrictions / or allergies, please let us know so..." vs Android "…restrictions or / allergies, please let us know so...". /takeout iOS "You can view / our menu here…" vs Android "You can view our / menu here…". /feedback iOS "Please let / us know about…" vs Android "Please let us / know about…".
- Timestamps 9:41 (iOS) vs 10:30 (Android).
- Status bar: iOS shows a standard status bar. Android shows only an empty blue band.
- Header: iOS "< Back", centred title + subtitle, avatar at right. Android back arrow, avatar + left-aligned title, call + ⋮.
- Input bar: iOS attach left, sticker icon + mic right, Send button when there is text. Android smiley left, attach + mic right, and with text no send button is visible.
- Content strings, messages, assets and wallpaper are identical.

## 8. Old-design elements

- iOS (pre‑iOS 26 Telegram): opaque light nav bar with a text "< Back" button and a centred title. Classic bubbles with tails. Flat input bar with a separate paperclip, a rounded field with the old sticker icon, and a separate mic. The suggestion panel is a flat white list with hairline separators and a header row. The "page sheet" recede animation was likely made in post. The current iOS app (telegram-ios-master) uses the newer glass-style nav/input chrome. Exact panel look (header, row height, corner radii), send button style and the quick-reply panel expansion behaviour are UNKNOWN until verified in the current build.
- Android: blue flat action bar with a white back arrow. Empty status band (status bar icons removed). Old input bar layout (smiley left, attach/mic right, send button not shown with text — probably edited out or an old state). Flat white panel with no header. The current Android app (tmessages-beta-private) may differ in action-bar/input styling, send button and panel corners: UNKNOWN, verify.
- Tap ring: custom post-production overlay. The current pipeline's tap indicator should be used instead, consistently across platforms.
- "+7 MORE" style pill: the iOS key `ChatList.ItemMoreMessagesFormat_any` ("+%d MORE") and Android `BusinessRepliesMore_other` ("+%d more") exist in the current repos, so the pills remain, but styling may differ.
- Fonts: iOS SF Pro, Android Roboto (unchanged families; sizes/weights in the current design unknown).

## 9. Demo-mode requirements

Seed offline:
- Own account: Telegram Premium + Business (quick replies are a Business feature). Own profile photo = coffee-cup logo (used as the quick-reply row icon).
- Contact/peer "Evelyn": Premium (star badge), status "online" (frozen), avatar photo.
- Chat history (all "Today", time 9:41 iOS / 10:30 Android), oldest → newest: 👋 (incoming, animated emoji) · "Hi, what are your hours today?" (in) · "We are open from 11 AM to 8 PM every day" (out, read ✓✓) · "Can I see the menu?" (in) · document menu.pdf 1.2 MB with thumbnail + caption "Here’s our latest menu" (out, read) · "Do I need to make a reservation?" (in).
- Quick replies (9 shortcuts, in this order): /menu (document menu.pdf + caption) · /hours (text) · /special (photo + caption) · /reservation (text) · /favorites (photo + text; 1 message shown) · /allergies (8 messages → "+7") · /payment (text) · /takeout (4 messages → "+3") · /feedback (text). The full texts of favorites/allergies/payment/takeout/feedback and their extra messages are UNKNOWN. Only the truncated first lines are visible, so they must be written.
- Animated emoji pack (👋) available offline; default wallpaper.
- Loop: a duplicate of the opening block (see §6) injected at the end, with a "Today" separator.
- Server-config gates: Business quick-replies feature enabled, "/" shortcut suggestions in private chats for business accounts, no network-dependent spinners (upload/sending must complete instantly and show read ✓✓ at once).

Must work offline: the "/" suggestion panel with local quick replies; filtering by typed text; sending a quick reply (text and media) as a local message with no progress or clock icon and instant read status; the incoming message injection; media thumbnails loaded from local files.

Scripted interactions (frames at 60 fps):
- Input focused with the keyboard up (below the crop) from frame 0; cursor visible at frames 0 and 599.
- Type "/" @31 (Android @32) → panel opens to half height with a spring (~28 frames).
- Expand the panel to full height @90–149 (drag/scroll, NO tap indicator shown), with the list scrolled so /special (iOS) or /hours (Android) leads.
- Type "reservation" one char every 2 frames @162–182; the panel collapses to one row @180–204.
- Tap /reservation: indicator 278–299, tap @300 → send; the panel closes and the bubble appears @300–319.
- Inject incoming "Thanks! Do you have any specials?" @341 (scroll 341–359).
- Type "/" @381 (Android 383) → panel half height by ~409.
- Tap /special: indicator 428–449, tap @450 → photo message sent @450–479.
- Hold 480–560.
- Scripted scroll @561–599 to the duplicate block (deterministic offset, ≈780 px at 720 px width ≈ 436 pt).
- Remake output: 780×1170 px, screen width 402 pt (≈1.94 px/pt), 60 fps, top region, standard status bar (iOS 9:41; Android per pipeline: 10:30, time + Wi‑Fi + battery).

## 10. Localization

UI strings (language pack):
- iOS: "Back" (`Common.Back`), "online" (`Presence.online`), "Today" (`Weekday.Today` / date header), "Message" (`Conversation.InputTextPlaceholder`), "Edit Quick Replies" (`Chat.CommandList.EditQuickReplies`), "+%d MORE" (`ChatList.ItemMoreMessagesFormat_any`), file size format "1.2 MB", time format "9:41".
- Android: "online" (`Online`), "Today" (chat date header; key to confirm), "Message" (`TypeMessage`), "+%d more" (`BusinessRepliesMore_other`), file size "1.2 MB", time format "10:30".
Content strings (need a translation per language): "Evelyn" (name, may be localized to a local name); all 6 history message texts; "menu.pdf" (file name, optionally localized); the 9 shortcut names /menu, /hours, /special, /reservation, /favorites, /allergies, /payment, /takeout, /feedback (decide whether to localize; shortcut names are typed in the scenario, so typing length/timing changes); all 9 quick-reply texts (incl. the unknown remainder of 5 of them and the extra messages of /allergies and /takeout); "Thanks! Do you have any specials?"; the gnocchi caption with price "$16.50" (currency/format per locale); "We are open from 11 AM to 8 PM every day" (12h/24h per locale).
Timing-sensitive strings:
- Typed shortcut "reservation" (11 chars at 2 frames/char = 21 frames). In other languages the shortcut length changes the typing duration. Keep 2 frames/char and absorb the difference in the hold (#8, 73 frames), or type only enough characters to filter uniquely.
- Message lengths change bubble heights. That shifts the scroll distances (beats 10, 12, 17, 19) and whether "Do I need to make a reservation?" is fully visible in the start frame. The loop scroll distance must be computed per language from the layout.
- Row texts are truncated to 2 lines, so the panel heights are stable. The half-height panel must still show /special for the second tap.
- "Edit Quick Replies" and "+N MORE" length per language may wrap/truncate.

## 11. Verification

Independent check against the frames (native f_*.jpg, motion.csv, seam.txt) and ffprobe of both originals.

Checked:
- ffprobe: both files 720×1070, 60/1 fps, nb_frames 600, duration 10.000 s. Matches §2.
- seam.txt: iOS 1.42786, Android 1.37029. Matches §2 and §6.
- Motion onsets (value > 0.3 after ≥10 quiet frames; motion.csv line k = frame k):
  - iOS: 19 (👋 wave amplitude, row 1), 180 (filter/collapse, row 7), 279 (ring fade-in, row 9), 341 (incoming message, row 12), 381 (second "/", row 14), 429 (ring 2, row 16), 561 (loop scroll, row 19). All explained within ±1 frame.
  - Android: 19 (👋, row 1), 180 (row 7), 279 (ring, row 9), 293 (ring contraction, row 9), 341 (row 12), 383 (second "/", row 14), 430 (ring 2, row 16), 443 (ring-2 contraction, row 16), 561 (row 19). All explained.
  - Onsets hidden by continuous 👋 motion but visible as step rises: "/" @31 (iOS, 2.3) / @32 (Android, 1.8), expansion @90 (iOS 1.7) / @91 (Android), send @300 / @450. These match the rows. Typing 162–182 is visible as 0.1 spikes on even frames. The per-character timing was confirmed on input-field crops for both platforms (r@162 … n@182). The list filter starts at frame 180, when the field reads "/reservatio".
  - No row lacks motion. Holds 205–277, 320–340, 360–380 and 480–560 measure 0.0–0.3 (cursor blink only; blinking confirmed on 10-frame crops, with the cursor visible at 0 and 590).
- Strings: compared verbatim on iOS f_00000, f_00072, f_00156, f_00222, f_00288, f_00372, f_00438, f_00456, f_00522, f_00582 and Android f_00000, f_00072, f_00156, f_00288, f_00438, f_00522. All the messages, row texts, "+7 MORE"/"+3 MORE" (iOS), "+ 7 more"/"+3 more" (Android), the 9:41/10:30 timestamps, "Back", "online", "Today", "Message" and "Edit Quick Replies" match the §4 table, and so does the per-platform wrapping in §7. No string errors were found.
- Region/status bar/theme: iOS top crop with a standard status bar (9:41, cellular, Wi-Fi, battery). During the sheet state it turns black with white text (f_00156). Android has an empty blue band of about 0–50 px, which is darker during the expanded panel. Both are light theme. Confirmed.
- Wallpaper fixed: a 10-px wallpaper-only strip at the left edge is unchanged across the loop scroll (mean abs diff ≤ 0.17 between 540 and 555–599 on both platforms).
- Loop: the duplicate "Today" + 👋 in rest pose + opening messages scroll in (f_00582). Confirmed.
- Assets: nothing is missing from §5. Every visible image (Evelyn avatar, coffee-logo avatar, menu.pdf cover, gnocchi photo, favorites thumbnail, 👋, wallpaper, icons, tap ring) is listed.
- iOS vs Android differences (§7): the header row (iOS only), the sheet-vs-overlay expansion, the full-list scroll offset (iOS starts with a sliver of /hours, Android with a sliver of /menu), the counter casing and spacing, the row wrapping, the timestamps, the input bar (no Android send button with text), and the nav/action bar. All were spot-checked and confirmed.

Wrong → corrected:
1. Android row 18 said the TOP of the menu.pdf bubble is cut under the action bar. The frames (f_00522) show its BOTTOM, the caption line "Here’s our latest menu" + 10:30 ✓✓. Corrected.
2. The second tap ring centre was given as ≈(130, 890). The ring in f_00438 (both platforms) is centred at ≈(165, 870) and spans x≈0–330. Corrected in iOS row 16 and Android row 16. The first ring centre was refined to ≈(360, 940).
3. The Android rows 9/16 did not give the ring sub-timings, so the motion onsets at 292/293 and 442/443 had no frame reference. Added the fade-in (278–284 / 429–434) and contraction (292–299 / 442–449) frames.
4. Row styling: the storyboard said shortcuts are "bold black". In fact the leading "/" is accent blue and the name is black, and the whole shortcut is blue when it is the single filtered match. Corrected in §4.
5. iOS row 17: added that the new photo bubble cross-dissolves in, semi-transparent over the fading panel (f_00456), before the blur→sharp.

Structured-summary notes: the Android beat "ring fades in at ~(130,890)" and the iOS beat at 428 should read ≈(165,870). The Android hold at 480 shows the bottom (caption) of the menu.pdf bubble, not its top. Everything else in the summary checks out.


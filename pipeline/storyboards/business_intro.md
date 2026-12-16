# business_intro — storyboard (Telegram Premium / Business: "Intro")

Sources: `premium_promo_videos/ios/business_intro.mp4`, `premium_promo_videos/android/business_intro.mp4`. Frame numbers are source frame indices at 60 fps (t = frame / 60).

## 1. Summary

The clip shows the Telegram Business **Intro** feature: the custom card (title, description and sticker) that a business account shows inside an empty chat before the first message. The viewer sees three business chats in a row, each with no messages, only the intro card centred on a themed wallpaper: **Caitlyn's Closet** (vintage clothes, blue/violet theme, shopping-duck sticker), then **Pizzeria Napoli** (pizza delivery, orange/yellow theme with green accent, pizza-delivery-duck sticker), then **We Fix It** (computer and phone repair, green theme with blue accent, duck-with-devices sticker), then back to Caitlyn's Closet, which closes the loop. The takeaway is that every business can greet new customers with its own branded title, text and animated sticker, and the card fits each chat's theme. Nobody taps or types. The only "action" is a scale-up "pop" of the first card (0.50–1.27 s) that draws attention to it. The chat-to-chat changes are post-produced cross-dissolves (text dissolves line by line), not in-app navigation.

## 2. Format

| Property | iOS | Android |
|---|---|---|
| Pixel size | 720 × 1070 | 720 × 1070 |
| Duration | 9.000 s | 9.000 s |
| Frame count | 540 (0–539) | 540 (0–539) |
| fps | 60 | 60 |
| Region | TOP of the screen, but it is a shortened full chat screen: status bar, nav bar, chat area, and the input panel at the bottom edge (y≈990–1070). Confirms the placement fact (top part), and the input bar is visible too. | Same: status-bar strip, header, chat area, input panel at the bottom (y≈980–1070) |
| Status bar | Visible: "9:41" on the left; cellular (4 bars), Wi-Fi, full battery on the right; black glyphs on a light background | The status-bar strip (y 0–~55) is present but **empty**: header colour with no clock or icons (icons removed in the edit) |
| Theme | Light (light nav bar ≈#F6F6F1, white input field) | Light app theme, with the per-chat coloured header (chat theme) |
| Seam (first vs last mean abs diff) | 1.32083 | 1.34548 |
| Loop clean | No (> 0.5) | No (> 0.5) |

The final deliverable must be 780 × 1170 with a 402 pt-wide screen. The source aspect ratio is 0.673; the target is 0.667.

## 3. Timeline

The motion.csv curves of iOS and Android are almost identical frame by frame (same edit, same timing). One table is shared and the platform differences are noted after it. Low background motion (0.1–0.6) all through the clip comes from the animated stickers and the animated avatars. The wallpaper does not animate outside the transitions.

### iOS (and Android; same frame numbers)

| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 29 | 30 f / 0.50 s | Caitlyn's Closet chat, intro card at rest. The sticker plays: the striped bag at the top left flies and shrinks (0–12), the duck glances and blinks, sparkles appear above the cap and the duck squints (~20–30; this is the motion onset at f22 on both platforms) | no | sticker (shopping duck), avatar 💃 (animated) |
| 2 | 30 | 0.500 | 47 | 18 f / 0.30 s | **Card pop**: the whole intro card scales up from 1.00 to ≈1.115 (card x 125–593 → 98–620 px), anchored at its centre. The card fill darkens and a soft edge shadow appears. Text and sticker scale with it | no visible tap (no ring/touch) | intro card (scale, fill darkness, shadow), sticker (the yellow bag pops in ~36–48), avatar |
| 3 | 47 | 0.783 | 59 | 13 f / 0.22 s | Hold at the enlarged scale | no | sticker (the bag turns yellow → green), avatar |
| 4 | 60 | 1.000 | 76 | 17 f / 0.28 s | The card scales back to 1.00 and the fill returns to its normal tint | no | card scale, sticker, avatar |
| 5 | 77 | 1.283 | 109 | 33 f / 0.55 s | Rest. The sticker loops on: sparkles (~84), the bag pops again (~96), the duck squints (~108) | no | sticker, avatar |
| 6 | 110 | 1.833 | 119 | 10 f / 0.17 s | Transition 1 begins: the card text starts to dissolve **top line first** (blur + fade + slight upward drift) | no | card title/text lines |
| 7 | 120 | 2.000 | 150 | 31 f / 0.52 s | **Transition 1: Caitlyn's Closet → Pizzeria Napoli** (cross-dissolve). The wallpaper gradient fades blue/violet → orange/yellow, the card tint goes blue → brown-orange, and the accent colour goes blue → green (back chevron, badge, "online"). The old title slides up about 6 px and fades out (~126–138), and "Pizzeria Napoli 🤌" fades in moving up into place (~135–150). Old text lines dissolve away and the new ones appear line by line top→bottom with blur→sharp (~129–150). The old sticker shrinks and fades (~126–141), and the new sticker fades/scales in (~138–150). The avatar crossfades 💃 → 🍕 (~138–148) | no | wallpaper, card tint, title, subtitle colour, back button colour, avatar, card text, both stickers |
| 8 | 151 | 2.517 | 191 | 41 f / 0.68 s | Pizzeria Napoli at rest. Sticker: the duck holds a pizza box, a loading spinner on the lid turns into a ✓ (≈150–175), then the eyes turn to sunglasses-like discs (≈180) and to green "$" eyes (≈190) | no | sticker, avatar (🍕 slice assembling ~144–228) |
| 9 | 192 | 3.200 | 224 | 33 f / 0.55 s | Near-static hold ("$" eyes, motion ≈ 0.01) | no | avatar only (slight) |
| 10 | 225 | 3.750 | 247 | 23 f / 0.38 s | Sticker: the box opens to show a pizza and the duck smiles with closed eyes | no | sticker |
| 11 | 248 | 4.133 | 285 | 38 f / 0.63 s | Static hold (sticker on its last frame, avatar settled) | no | nothing (≈0.01) |
| 12 | 286 | 4.767 | 299 | 14 f / 0.23 s | Transition 2 begins: the card title drifts up and blurs (from ~290), then the first text line goes | no | card text lines |
| 13 | 300 | 5.000 | 345 | 46 f / 0.77 s (main 300–333) | **Transition 2: Pizzeria Napoli → We Fix It**. Same dissolve recipe: wallpaper orange → green, card tint orange → green, accent green → blue, title "Pizzeria Napoli 🤌" out and "We Fix It 🔧" in, text replaced line by line, pizza duck out and device duck in (duck with phone + monitor at ~324). The avatar crossfades 🍕 → "FIX" (~318–330) | no | wallpaper, card, title, accent, avatar, text, stickers |
| 14 | 346 | 5.767 | 372 | 27 f / 0.45 s | We Fix It at rest: the duck peeks from behind a CRT monitor with the Telegram logo, and a glare sweeps the screen (≈336–348) | no | sticker, avatar ("FIX" → tools) |
| 15 | 373 | 6.217 | 414 | 42 f / 0.70 s | Sticker: the monitor becomes a laptop (373–395), then a glare sweeps the laptop (≈396–414) | no | sticker, avatar (wrench/tools animation) |
| 16 | 415 | 6.917 | 430 | 16 f / 0.27 s | Low-motion hold (laptop) | no | sticker idle, avatar |
| 17 | 431 | 7.183 | 455 | 25 f / 0.42 s | Sticker: the laptop becomes a smartphone (Telegram logo) | no | sticker |
| 18 | 456 | 7.600 | 466 | 11 f / 0.18 s | Phone pose, the duck winks, glare on the phone | no | sticker, avatar (tools → "FIX" text, ~456–486) |
| 19 | 467 | 7.783 | 479 | 13 f / 0.22 s | Transition 3 begins: the title "Computer and Phone Repair" blurs/drifts up from ~467–470, top line first (iOS motion onset f467 also includes the avatar re-forming "FIX") | no | card text |
| 20 | 480 | 8.000 | 508 | 29 f / 0.48 s | **Transition 3: We Fix It → Caitlyn's Closet**. Wallpaper green → blue/violet (accent stays blue), title "We Fix It 🔧" out and "Caitlyn's Closet ★" in (~489–504), text replaced line by line, phone duck out and shopping duck in (its animation restarts: sparkles at ~495–504). The avatar crossfades "FIX" → 💃 (~498–510) | no | wallpaper, card tint, title, avatar, text, stickers |
| 21 | 509 | 8.483 | 523 | 15 f / 0.25 s | Tail: the last Caitlyn text line ("and at our store in Brooklyn.") finishes sharpening, and the card settles. On Android this tail is slightly stronger (0.6–0.9 vs 0.4–0.7) | no | card text, sticker (bag pops yellow at ~516) |
| 22 | 524 | 8.733 | 539 | 16 f / 0.27 s | Caitlyn's Closet at rest. The sticker bag turns yellow → orange → striped, ready to match frame 0 | no | sticker, avatar |

### Android
Same rows, same frame numbers: the Android motion curve matches iOS within ±0.1 on most frames, but not in the Android-only header crossfades (e.g. f316 1.12 vs 1.58, f515 0.52 vs 0.90). The differences are only in chrome (see §7) plus a slightly stronger tail in rows 21 and 13 (frames 315–329 and 510–523 are about 0.2–0.4 higher), caused by the coloured header crossfading (slate #527B94 → green #407B45 → sky blue #5A8FBC → slate).

## 4. Screens & UI

Screens in order: **Chat "Caitlyn's Closet" (empty, intro card)** → **Chat "Pizzeria Napoli" (empty, intro card)** → **Chat "We Fix It" (empty, intro card)** → **Chat "Caitlyn's Closet"** again. There are no menus, sheets or keyboards.

UI elements per screen:
- iOS: status bar; nav bar (back chevron + circular unread badge "2" on the left, title + emoji status/premium star centred, "online" under it in the accent colour, round avatar on the right); chat area with the pattern wallpaper and a centred translucent rounded-rect intro card (bold white title, regular white 3-line centred text, sticker ≈ 300 px below); input panel (paperclip, rounded "Message" field with a sticker icon inside on the right, microphone).
- Android: blank status strip in the header colour; ActionBar in the chat-theme colour (← back arrow, round avatar, title + emoji status/star, "online" under it, phone icon, ⋮ overflow); chat area with wallpaper and the intro card; input panel (smiley emoji button, "Message" hint, paperclip, microphone) on white.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome (status bar) | status bar, left | iOS |
| 2 | ui chrome (unread counter) | badge next to the back chevron, all three chats | iOS |
| Caitlyn's Closet | user content (business name) | nav bar title (iOS centre; Android next to the avatar) | iOS, Android |
| ★ (blue star on iOS, pale white star on Android) | ui (Premium badge) | right after "Caitlyn's Closet" | iOS, Android |
| Pizzeria Napoli | user content | nav bar title | iOS, Android |
| 🤌 | user content (emoji status) | right after "Pizzeria Napoli" | iOS, Android |
| We Fix It | user content | nav bar title | iOS, Android |
| 🔧 | user content (emoji status) | right after "We Fix It" | iOS, Android |
| online | ui chrome (presence) | under the title (iOS: accent blue, green in Pizzeria; Android: white-ish on the header) | iOS, Android |
| Affordable Vintage Styles | user content (intro title) | Caitlyn's Closet intro card, bold, line 1 | iOS, Android |
| We buy and sell vintage / designer clothes, both online / and at our store in Brooklyn. | user content (intro text; "/" = line breaks as rendered, same on both) | Caitlyn's Closet card | iOS, Android |
| We deliver! | user content (intro title) | Pizzeria Napoli card | iOS, Android |
| Rated "Best of London" 2023, / our signature pizzas are available / for delivery and takeaway. | user content (straight double quotes) | Pizzeria Napoli card | iOS, Android |
| Computer and Phone Repair | user content (intro title) | We Fix It card | iOS, Android |
| Cracked screen, black screen or / blue screen – we fix them all at / affordable prices! | user content (en dash "–") | We Fix It card | iOS, Android |
| Message | ui chrome (input placeholder) | input field | iOS, Android |
| FIX | asset text (inside the animated avatar custom emoji, not translatable text) | We Fix It avatar | iOS, Android |

No timestamps, message bubbles, counters other than "2", or footers appear. The current apps add a footer under the intro card ("%@ added the message above for all empty chats how?"); it is **not** in the old clip.

## 5. Assets

| asset | type | description | animated | where used | platform | origin |
|---|---|---|---|---|---|---|
| Caitlyn's Closet avatar | avatar | 💃 dancing-woman animated emoji on a round pink→violet→blue diagonal gradient (Telegram "emoji avatar"/animated profile photo) | yes | nav bar avatar | both | Telegram animated emoji 💃 + gradient: can be built from the app's emoji-avatar builder; ideally a rendered profile video (MP4) |
| Pizzeria Napoli avatar | avatar | 🍕 animated emoji (the slice draws/assembles, then rests) on a flat mint green (#B4F5C8-ish) circle | yes | nav bar | both | Telegram animated emoji 🍕 on an emoji-avatar background |
| We Fix It avatar | avatar | animated custom emoji: green pixel-style "FIX" lettering, then a wrench/screwdriver/tools animation, back to "FIX"; cyan→blue gradient circle | yes | nav bar | both | custom emoji from an unknown pack: **source file needed** (TGS/WEBM custom emoji or the final avatar MP4) |
| Premium star | icon | blue star (iOS, accent colour), pale white star (Android) after the name | no | Caitlyn's Closet title | both | app-bundled (Premium badge) |
| 🤌 emoji status | custom emoji | pinched-fingers emoji (Apple-style on iOS; the same artwork on Android) | appears static | Pizzeria title | both | emoji status, Telegram standard emoji set |
| 🔧 emoji status | custom emoji | wrench | appears static | We Fix It title | both | emoji status, Telegram standard emoji set |
| Shopping duck sticker | sticker | Utya-style yellow duck in a blue cap with a price tag, holding a phone and credit card, shopping bags around it; one bag flies and changes colour (striped/yellow/green/cyan), sparkles | yes (loops) | Caitlyn's Closet intro | both | Telegram duck sticker, set unknown: **TGS file needed** |
| Pizza duck sticker | sticker | duck in a red/yellow cap with a pizza box: spinner → ✓ on the lid, sunglasses → "$" eyes, box opens showing pizza, happy closed eyes | yes (plays once and holds the last frame) | Pizzeria intro | both | Telegram duck sticker, set unknown: **TGS needed** |
| Device duck sticker | sticker | duck with a CRT monitor (Telegram logo) → laptop → smartphone, glare sweeps, wink | yes | We Fix It intro | both | Telegram duck sticker, set unknown: **TGS needed** |
| Wallpaper Caitlyn's Closet | wallpaper | Telegram doodle pattern (cats, elephant, drum, teapot, flowers, planet…) over a teal→violet→sky-blue gradient | static within the screen | Caitlyn chat | both | Telegram pattern wallpaper + gradient (likely a chat theme or a custom per-chat wallpaper: **exact slug/colours unknown**) |
| Wallpaper Pizzeria | wallpaper | same doodle pattern over a yellow→orange→salmon gradient; accent green | static | Pizzeria chat | both | same: unknown slug/colours |
| Wallpaper We Fix It | wallpaper | same doodle pattern over a green→yellow-green gradient; accent blue | static | We Fix It chat | both | same: unknown slug/colours |
| Chat-theme header colours | colour | Android header (decoded from the mp4): Caitlyn #527B94, Pizzeria #407B45, We Fix It #5A8FBC; iOS accent: blue / green / blue | — | header/back/online | Android (header), iOS (accent) | chat theme |
| Intro card tint | colour | translucent service-bubble tint taken from the wallpaper (varies across the card with the gradient; e.g. at x140,y700: #749FD3 Caitlyn, #D49A5A Pizzeria, #95AD7F We Fix It; earlier estimates #80ABCB / #D0A362 / #8AAC79) | — | card | both | app-generated |
| UI icons | icon | iOS: back chevron, paperclip, sticker icon, mic; Android: ← arrow, phone, ⋮, smiley, paperclip, mic | no | chrome | both | app-bundled |

## 6. Loop

- Seam: iOS 1.32, Android 1.35. Not a perfect loop (the threshold is 0.5).
- What differs (amplified difference first vs last): (a) the Caitlyn shopping-duck sticker is at a slightly different phase, most visibly the top-left flying bag; (b) the 💃 avatar is at a different animation phase; (c) low-level edge differences over the whole frame (wallpaper pattern, text, icons), consistent with a sub-pixel offset/re-render in the edit or compression. Composition and layout are otherwise the same.
- End state that must equal the start state: Caitlyn's Closet chat, card at scale 1.0, blue/violet wallpaper, blue accent, the sticker at the phase where the striped bag sits at the top left just after its pop (about 36 frames after the sticker restarts; in the original the sticker restarts at ~frame 503 and frame 539+1 ≡ 0), and the avatar 💃 at the same phase.
- How to design the remake loop: the scenario already returns to its start (chat 1 → 2 → 3 → 1). To close it exactly: (1) drive the sticker playback by clip time in demo mode (seek the Caitlyn sticker so that sticker-frame(0) = sticker-frame(540)), or start the take mid-Caitlyn and cut at a matched sticker frame; (2) do the same for the animated avatar, which needs a loop length that divides the 9 s or a frame seek; (3) put the cut point at a static moment (rows 1/22), not during the card pop; (4) use the same final crop and no sub-pixel moves so the static chrome is bit-identical.

## 7. iOS vs Android

- Scenario, order, timing, content, wording, line breaks, stickers, avatars and transitions: **identical** (motion curves match frame for frame; both 540 f).
- Nav bar: iOS has a light neutral bar with a centred title, back chevron + unread badge "2", and the avatar on the right; Android has a full-colour chat-theme ActionBar (colour changes per chat during the transitions), ← arrow, avatar on the left next to a left-aligned title, phone and ⋮ icons on the right, and no unread badge.
- Status bar: iOS shows 9:41 + signal/Wi-Fi/battery; Android shows an empty status strip.
- Premium star: blue (iOS accent) vs pale white (Android, on the coloured header).
- Accent: on iOS the chat theme recolours the back button, badge and "online" (blue/green/blue); on Android it recolours the header.
- Input panel: iOS has paperclip | field "Message" + sticker icon | mic on a light grey bar; Android has smiley | "Message" | paperclip | mic on white.
- Fonts: SF Pro (iOS) vs Roboto (Android). The card text wraps identically.
- Android transitions show extra motion because the header colour crossfades too.

## 8. Old-design elements

- iOS nav bar: an opaque light bar with a hairline separator, a plain back chevron with a filled unread-badge circle, and a flat round avatar. The current telegram-ios-master build probably uses the newer (iOS 26 "glass") nav/back buttons and floating input. **Verify in the build: unknown.**
- iOS input panel: a full-width opaque bar with the paperclip outside the field; the current design may use a floating capsule. Unknown, verify.
- The intro card has no footer. Current apps (Chat.EmptyStateIntroFooter / GreetingHow) render "<Name> added the message above for all empty chats **how?**" under the card. It will appear unless the demo hides it (decision needed).
- Card styling: corner radius, tint opacity and paddings may differ in the current builds (unknown).
- Android ActionBar: a solid theme-coloured header. Current Android chat themes and header styling may differ (unknown, verify in tmessages-beta-private).
- Android status bar was blanked; the new requirement is a standard status bar.
- The card "pop" (scale 1.115 plus darkening) and the text-dissolve transitions are post-production effects, not app UI.
- Emoji artwork: the Apple emoji 🤌/🔧 on iOS; Android shows the same Apple-style artwork (Telegram's emoji set), which may change in current builds.

## 9. Demo-mode requirements

Seed offline:
- The account can be any account. The three peers must be **Business/Premium users** with: names "Caitlyn's Closet", "Pizzeria Napoli", "We Fix It"; Premium flag (star) for Caitlyn; emoji status 🤌 for Pizzeria and 🔧 for We Fix It; presence "online"; animated (video/emoji) profile photos as in §5; a **business intro** (title, description, sticker document) on each; and **empty chat history** in each so the intro card is shown.
- A per-chat theme/wallpaper for each chat (gradient + doodle pattern; on Android the header colour follows the theme) with the accent colours listed in §5.
- iOS: the back-button unread badge must read "2" (total unread in other chats = 2, e.g. two other dialogs with one unread each, or one dialog with 2).
- The sticker TGS documents and the custom emoji (FIX/tools avatar) must be cached locally.
- Decide whether the "added the message above for all empty chats how?" footer is hidden (it would be the only difference from the old storyboard).
- Server-config gates: Business features (intro) must render without a network; the premium/business flags must come from the seeded user objects.

Functionality that must work without a network: opening a chat with a cached peer, the intro empty-state node with sticker playback, animated avatar playback, emoji statuses, chat themes/wallpapers, presence text.

Scripted interactions (no user-visible taps in the original):
- 0.50–0.78 s: card pop scale-up to 1.115 (18 f), hold 13 f, 1.00–1.28 s scale-down (17 f). Either script it as a demo-mode animation on the intro node, or add it in post. Do NOT really tap the sticker: in current apps a tap on the intro sticker can send it.
- Chat switches at 1.83–2.52 s, 4.78–5.77 s, 7.78–8.48 s: the original is a cross-dissolve with line-by-line text blur. In-app options: open the next chat with a non-animated replace and do the dissolve in post, or implement a demo crossfade. In either case keep the onsets (dissolve starts at f110/f288/f467, full crossfade f120–150/f300–333/f480–508).
- Sticker playback must start at defined frames: the Caitlyn sticker restarts at ≈ f503 so that it matches f0; the pizza sticker plays once (spinner → ✓ → $ eyes → box opens at f225–247) and holds; the device sticker morphs at f373 and f431.
- Avatar animations: playback phase controlled so the loop matches.

## 10. Localization

UI strings (from the language pack):
- "online" (presence; iOS `LastSeen.Online`, Android `Online`)
- "Message" (input placeholder; iOS `Conversation.InputTextPlaceholder`, Android `TypeMessage`)
- the "9:41" status-bar time (system; usually kept as 9:41)
- the unread badge number "2" (digits; locale numerals for Arabic/Persian if the app localizes them)
- if the current footer is kept: iOS `Chat.EmptyStateIntroFooter` "%@ added the message above for all empty chats" + `Chat.EmptyStateIntroFooterAction` "how?"; Android `GreetingHow` "%s added the message above for all empty chats **how?**"

Content strings (one translation per language needed):
- Business names: "Caitlyn's Closet", "Pizzeria Napoli", "We Fix It" (decide whether proper names stay or get localized)
- Intro titles: "Affordable Vintage Styles", "We deliver!", "Computer and Phone Repair"
- Intro texts: "We buy and sell vintage designer clothes, both online and at our store in Brooklyn." / "Rated "Best of London" 2023, our signature pizzas are available for delivery and takeaway." / "Cracked screen, black screen or blue screen – we fix them all at affordable prices!"
- Locale-specific punctuation: the quotes around "Best of London" (« », „ “, 「 」…) and the en dash.

Length and timing notes:
- The card width is fixed and the text wraps. Longer languages (de, ru, uk, fr, es, pt, it, tr) may wrap to 4–5 lines and push the sticker down or grow the card. Keep the card within the visible area; the line-by-line dissolve gets more steps but should keep the same overall duration.
- Long localized names can truncate the nav title, with the emoji status after it (iOS centred title; Android left title between the avatar and the icons).
- RTL (ar, fa, he): the Android header mirrors (back arrow and avatar side). The text dissolve should still run top→bottom.
- The "FIX" lettering in the We Fix It avatar is part of a custom emoji graphic and is not localizable without a new asset.

## 11. Verification

Independent check against the frames, motion.csv and ffprobe (both platforms).

Checked:
- ffprobe: iOS and Android both 720 × 1070, 60/1 fps, 9.000 s, 540 frames. Correct as written.
- seam.txt: iOS 1.32083, Android 1.34548. Correct as written.
- Motion onsets (rise above 0.3 after at least 10 frames below 0.3). iOS: f22, f113, f227, f301, f374, f433, f467. Android: f22, f113, f227, f301, f374, f433 (no separate f467 onset on Android because f459 is 0.31). Each one has a matching row: f22 is the sparkle/squint inside row 1, f113 is row 6 (110), f227 is row 10 (225), f301 is row 13 (300), f374 is row 15 (373), f433 is row 17 (431), and f467 is row 19, which now starts at 467. The card pop (row 2) and the transition peaks (rows 7, 20) start during low continuous sticker motion, so they are not separate onsets. That is expected. No row lacks motion: rows 9 and 11 are holds where the low values are as described.
- Strings: native frames 0, 264, 360 and 402 (both platforms where they exist), contact sheets (iOS 004/005, Android 002), and 3-frame crops of all three text dissolves (iOS 104–121, 282–299, 464–481). Every name, intro title, intro text (line breaks included), "online", "Message", "9:41", "2", 🤌 and 🔧 matches the string table verbatim.
- Region, status bar and theme: iOS has a visible standard status bar (9:41, signal, Wi-Fi, battery). Android has an empty status strip in the header colour. Both use a light theme. Correct.
- Card pop: at y=700 the right card edge moves from x≈600 (f0) to ≈619 (f47–52). That fits a scale of ≈1.11–1.12. Correct.
- Assets: avatars (💃 gradient, 🍕 on mint, FIX/wrench custom emoji on a mint→cyan→blue gradient), Premium star, emoji statuses, three duck stickers, doodle wallpaper with three gradients, and the icons. No asset was missing from §5.
- iOS vs Android: centred iOS title with badge "2" and the avatar on the right, against the coloured Android ActionBar with the avatar on the left plus phone and ⋮ icons. The input panels differ as described, and the text wraps the same way. Correct.

Wrong and corrected:
- Android header colours: changed from #557E92 / #448646 / #5E92B9 to the decoded values #527B94 / #407B45 / #5A8FBC. The Pizzeria green was the furthest off.
- iOS nav bar colour: changed from "#F2F7F1-ish" to ≈#F6F6F1.
- Transition 3 start: moved row 19 from f472 to f467, because the title blur starts at ≈467–470 and the iOS motion onset is at f467. Row 18 is shortened to 456–466, and the onset list in §9 now gives f467.
- Row 1 now says that the f22 onset comes from the sparkles and the squint.
- "Android curve within ±0.1 on every frame" was false. The Android header crossfades differ by up to ≈0.45 (rows 13 and 21), and the text now says so.
- Intro card tint: sampled values were added, with a note that the tint changes across the card.

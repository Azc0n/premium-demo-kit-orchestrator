# message_privacy_legacy — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/message_privacy_legacy.mp4`, `premium_promo_videos/android/message_privacy_legacy.mp4`.
All frame numbers are SOURCE frame indices at 60 fps (frame N = N/60 s). Frame boundaries come from motion.csv (line for frame N = diff of N vs N-1); tap-ring onsets were read from frames and are accurate to about ±2 frames.

## 1. Summary

The clip shows the Premium feature "Message Privacy": who can send you new messages. The account is **Stealth Duck**, a Premium user with an emoji status. It opens Settings → Privacy and Security, scrolls to the **Messages** row (currently "Everybody"), opens it and switches "Who can send me messages" from **Everybody** to **My Contacts and Premium Users**. A 3D card-flip (added in editing, not an app transition) then shows the other side: the chat with Stealth Duck as a non-Premium stranger sees it. The chat is empty and shows the placeholder "Subscribe to **Premium** to message **Stealth Duck**." with an animated lock and a **Get Premium** button. A second flip returns to the Settings start screen, and the clip loops. The viewer should notice two things: a Premium user can block messages from non-contacts who are not Premium, and the stranger is told they need Premium to write.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 10.500 s |
| frame count | 630 (0–629) |
| fps | 60 |
| region | TOP of the phone screen (status bar → nav bar → content). Confirmed: the PLACEMENT FACT holds. No tab bar or input panel is visible. |
| status bar | Visible, standard iOS bar. Settings/Privacy/Messages segments show **10:38**; the chat segment (≈402–583) shows **9:41**. Right side: cellular 4 bars, Wi-Fi, full battery. No carrier name, no percentage. |
| theme | Light (iOS grouped-list grey `#EFEFF4`-like background, white cells). The chat uses a colourful gradient wallpaper. |
| seam (first vs last) | 1.91525 |
| loop clean | **No** (seam > 0.5) |
| extra | Frame 0 and frames 390–449 and 570–629 have black rounded top corners (the screen as a rounded card on black). This is the 3D-flip comp. Frames 1–389 and 450–569 are full-bleed. |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 |
| duration | 10.500 s |
| frame count | 630 (0–629) |
| fps | 60 |
| region | TOP of the phone screen. Confirmed. |
| status bar | Status-bar AREA is visible (≈0–70 px: teal in Settings/Privacy/Messages, dark teal in chat) but it is **EMPTY**: no time, no icons. Unlike iOS, it has no standard status bar content. |
| theme | Light, old Telegram Android default (teal `#4FA9A1`-ish action bar, white list, light-grey `#F0F0F0` section dividers/footers). |
| seam | 1.80265 |
| loop clean | **No** (seam > 0.5) |
| extra | Same black rounded-corner mask at frame 0, 390–449 and 570–629. |

## 3. Timeline

Tap indicator style (both): a semi-transparent ring overlay drawn in editing, not the OS touch indicator. It fades in large (outer Ø ≈ 330 px of 720), then contracts to Ø ≈ 200 px ("press"), then fades out/expands slightly. iOS ring colour is light blue (≈ #4A86E8 at ~35 % alpha). Android ring colour is light green (≈ #5CBF8A at ~30 % alpha). Ring centres are given in source px (x, y of 720-wide frame).

### iOS
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 0 | 1 | First frame: last frame of the flip-back comp, Settings top with black rounded top corners | no | – |
| 2 | 1 | 0.017 | 1 | 1 | Corner mask disappears (pop, diff 1.47) | no | corner mask |
| 3 | 2 | 0.033 | 15 | 14 | Hold: Settings root at top (QR icon, Edit, big avatar, name + emoji status, phone, Change Emoji Status / Change Profile Photo / Set Username, Wallet / My Stories, Saved Messages) | no | emoji status (animated) |
| 4 | 16 | 0.267 | 21 | 6 | Scroll starts (finger drag, no ring). Avatar starts shrinking/blurring up into the top | no | list content, avatar, name, phone |
| 5 | 23 | 0.383 | 58 | 36 | Fast scroll up. Avatar collapses; the compact nav bar appears (~frame 30–36) with title "Stealth Duck 🎓" and a search icon replacing QR/Edit. Wallet…Chat Folders and Notifications…Language groups come up | no | list, nav bar (title fade-in, separator), avatar |
| 6 | 59 | 0.983 | 86 | 28 | Scroll decelerates and settles. Visible: Devices 3, Chat Folders, Notifications and Sounds, Privacy and Security, Data and Storage, Appearance, Power Saving Off, Language English, Telegram Premium, Gift Premium NEW. Updates are uneven (alternating static frames 60, 62, 65–66, 69, 71, 75: recorded at ~30 fps) | ring fades in ≈78 on "Privacy and Security", centre ≈(362, 500) | list (small), ring |
| 7 | 87 | 1.450 | 90 | 4 | Ring at max size | ring max | – |
| 8 | 91 | 1.517 | 98 | 8 | Ring contracts (press) | ring contracting | ring |
| 9 | 99 | 1.650 | 106 | 8 | "Privacy and Security" cell highlighted grey (selection) | small ring | ring fading |
| 10 | 107 | 1.783 | 138 | 32 | iOS push to "Privacy and Security": new screen slides in from the right, old one slides left with dimming; nav title cross-fades "Stealth Duck" → "Privacy and Security", "Back" appears. Ring fades out by ≈120 | ring fades | whole screen, nav title, back button |
| 11 | 139 | 2.317 | 161 | 23 | Hold: Blocked Users 9, Passcode & Face ID Off, Two-Step Verification Off, Auto-Delete Messages Off, footer, PRIVACY: Phone Number…Bio | no | – |
| 12 | 162 | 2.700 | 205 | 44 | Scroll down (drag, no ring) until "Messages Everybody" sits at y≈630 (row centre, ≈0.59 of frame height) and NEW CHATS FROM UNKNOWN USERS / Archive and Mute / AUTOMATICALLY DELETE MY ACCOUNT / If Away For 6 months are below. ~30 fps cadence (every 5th frame static) | no | list |
| 13 | 206 | 3.433 | 232 | 27 | Edit-made "lift" emphasis: the **Messages** cell scales up (~+4 % width, about full bleed) and gets a soft drop shadow. The final scroll settle overlaps (≈208–224) | no | Messages cell (scale, shadow), list settle |
| 14 | 233 | 3.883 | 238 | 6 | Hold, Messages cell lifted | no | – |
| 15 | 239 | 3.983 | 250 | 12 | Ring fades in on the Messages cell, centre ≈(372, 630), grows to max | ring on "Messages" row | ring |
| 16 | 251 | 4.183 | 260 | 10 | Ring contracts; cell scales back to normal and loses its shadow (≈252–258); cell highlighted grey ≈260 | ring contracting | ring, Messages cell |
| 17 | 261 | 4.350 | 292 | 32 | Push to "Messages" privacy screen (first moving frame 261, diff 5.09; clearly sliding by 262–263) (slide from right, title cross-fade "Privacy and Security" → "Messages") | ring fading | whole screen |
| 18 | 293 | 4.883 | 340 | 48 | Hold: WHO CAN SEND ME MESSAGES; ✓ Everybody; My Contacts and Premium Users; footer; link "What is Telegram Premium?" | no | – |
| 19 | 341 | 5.683 | 345 | 5 | Ring fades in over "My Contacts and Premium Users", centre ≈(360, 396) | ring on "My Contacts and Premium Users" | ring |
| 20 | 346 | 5.767 | 353 | 8 | Ring at max | ring max | – |
| 21 | 354 | 5.900 | 363 | 10 | Ring contracts. At **362** the checkmark jumps from Everybody to My Contacts and Premium Users (row highlight grey, fading out) | ring contracting | ring, checkmark, cell highlight |
| 22 | 364 | 6.067 | 389 | 26 | Hold with new selection (ring fades out ≈364–377, below motion threshold) | ring fading | ring alpha |
| 23 | 390 | 6.500 | 437 | 48 | 3D card flip (edit-made): screen shrinks to a rounded card on black and rotates about the vertical axis (edge-on ≈401–403). The back side is the chat with Stealth Duck (status bar 9:41), and the card scales back up to full frame | no | whole frame (3D transform), mask |
| 24 | 438 | 7.300 | 449 | 12 | Card settles to full frame (corner mask present until 449) | no | tiny scale settle |
| 25 | 450 | 7.500 | 450 | 1 | Single-frame blip (diff 1.43; corner mask removed) | no | mask |
| 26 | 451 | 7.517 | 481 | 31 | Hold on chat: header Back / "Stealth Duck" / "online" / avatar. Empty-chat placeholder card centred. Sparkle particles drift around "Get Premium" | no | sparkles (tiny white dots) |
| 27 | 482 | 8.033 | 512 | 31 | Lock Lottie plays (first shackle movement ≈483): the shackle springs open, wiggles and closes (fully open ≈492–506). The lock itself stays below the 0.3 threshold; the single-frame spike at 480 (0.66) is an H.264 keyframe pulse (GOP = 60: keyframes 0, 60 … 600), not content | no | lock icon |
| 28 | 513 | 8.550 | 569 | 57 | Hold on chat (sparkles continue) | no | sparkles |
| 29 | 570 | 9.500 | 618 | 49 | 3D flip back (edge-on ≈582–584) to Settings root at top (status bar 10:38); card scales back up | no | whole frame, mask |
| 30 | 619 | 10.317 | 629 | 11 | Final settle/hold, Settings root (corner mask still present, ~1 px residual drift) | no | tiny settle |

### Android
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 0 | 1 | First frame: Settings with black rounded top corners | no | – |
| 2 | 1 | 0.017 | 1 | 1 | Corner mask pops off (diff 0.94) | no | mask |
| 3 | 2 | 0.033 | 89 | 88 | Hold: Settings (old Android layout: teal header with ←, QR, search, ⋮; avatar, "Stealth Duck 🎓", "online"; camera-plus FAB; Account: phone, username, bio; Settings: Chat Settings, Privacy and Security, Notifications and Sounds). **No scroll** (iOS scrolls here) | no | emoji status (animated) |
| 4 | 90 | 1.500 | 94 | 5 | Ring fades in on "Privacy and Security", centre ≈(372, 958) | ring on "Privacy and Security" | ring |
| 5 | 95 | 1.583 | 102 | 8 | Ring at max | ring max | – |
| 6 | 103 | 1.717 | 109 | 7 | Ring contracts; Android ripple/highlight on the row | ring contracting | ring, ripple |
| 7 | 110 | 1.833 | 121 | 12 | Android push: "Privacy and Security" screen slides up a little and fades in over Settings; action bar becomes "← Privacy and Security". Ring still visible (fading by ≈125) | ring fading | whole screen |
| 8 | 122 | 2.033 | 154 | 33 | Hold: Security: Two-Step Verification Off, Auto-Delete Messages Off, Passcode Lock Off, Blocked Users 9, Devices 4, footer; Privacy: Phone Number, Last Seen & Online | no | – |
| 9 | 155 | 2.583 | 236 | 82 | Scroll down (drag, no ring) until "Messages ★ Everybody" sits at y≈724 (row centre, ≈0.67 of frame height). ~30 fps cadence (static frames 161, 170, 178, 186, 195, 203). From ≈216 the **Messages** row starts to lift (scale up + shadow, edit-made) while the scroll eases out | no | list, Messages row |
| 10 | 237 | 3.950 | 258 | 22 | Ring on the Messages row, centre ≈(372, 708) (fade-in ≈238, max ≈244–250, contracts ≈250–258); the row drops back flat ≈248–256 | ring on "Messages" row | ring, row |
| 11 | 259 | 4.317 | 269 | 11 | Push to "Messages" privacy screen (fade + slight slide up; action bar title cross-fade) | ring fading | screen |
| 12 | 270 | 4.500 | 340 | 71 | Hold: "Who can send me messages?" Everybody (radio ON), My Contacts and Premium users (radio off); footer; link | no | – |
| 13 | 341 | 5.683 | 345 | 5 | Ring fades in on "My Contacts and Premium users", centre ≈(360, 368) | ring on "My Contacts and Premium users" | ring |
| 14 | 346 | 5.767 | 353 | 8 | Ring max | ring max | – |
| 15 | 354 | 5.900 | 360 | 7 | Ring contracts | ring contracting | ring |
| 16 | 361 | 6.017 | 389 | 29 | Radio animation ≈362–371: Everybody radio empties and My Contacts radio fills; row ripple. A **✓ (done)** icon fades in at the right of the action bar ≈366–371. Then hold (ring fades out by ≈377) | ring fading | radios, done icon, ripple |
| 17 | 390 | 6.500 | 437 | 48 | 3D card flip to the chat (same comp as iOS) | no | whole frame |
| 18 | 438 | 7.300 | 449 | 12 | Settle | no | – |
| 19 | 450 | 7.500 | 450 | 1 | Single-frame blip (diff 0.51) | no | mask |
| 20 | 451 | 7.517 | 481 | 31 | Hold on chat: ← , avatar, "Stealth Duck", "online", call icon, ⋮; placeholder card | no | sparkles |
| 21 | 482 | 8.033 | 512 | 31 | Lock Lottie (open-wiggle-close), identical to iOS. Motion spike at 480 (0.46) is the H.264 keyframe pulse, not content | no | lock |
| 22 | 513 | 8.550 | 569 | 57 | Hold on chat | no | sparkles |
| 23 | 570 | 9.500 | 618 | 49 | 3D flip back to Settings | no | whole frame |
| 24 | 619 | 10.317 | 629 | 11 | Settle/hold on Settings | no | tiny settle |

## 4. Screens & UI

Screen order (both): Settings → Privacy and Security → Messages (privacy) → [flip] Chat with Stealth Duck as seen by a non-Premium user → [flip] Settings.

| text | kind | where | platform |
|---|---|---|---|
| 10:38 | ui (status bar) | status bar, Settings/Privacy/Messages | iOS |
| 9:41 | ui (status bar) | status bar, chat | iOS |
| (QR-code icon) | ui | Settings nav left | iOS |
| Edit | ui | Settings nav right | iOS |
| Stealth Duck | content (name) | Settings header (large) and collapsed nav title; chat title | both |
| (emoji status: duck with graduation cap and books) | content | after name in Settings (large and collapsed) | both |
| +888 0600 6659 | content (phone) | Settings header (iOS); Account row (Android) | both |
| Change Emoji Status | ui | Settings | iOS |
| Change Profile Photo | ui | Settings | iOS |
| Set Username | ui | Settings | iOS |
| Wallet | ui | Settings | iOS |
| My Stories | ui | Settings | iOS |
| Saved Messages | ui | Settings | iOS |
| Recent Calls | ui | Settings | iOS |
| Devices / 3 | ui / content counter | Settings | iOS |
| Chat Folders | ui | Settings | iOS |
| Notifications and Sounds | ui | Settings | both |
| Privacy and Security | ui | Settings row; Privacy screen title | both |
| Data and Storage | ui | Settings | iOS |
| Appearance | ui | Settings | iOS |
| Power Saving / Off | ui | Settings | iOS |
| Language / English | ui | Settings | iOS |
| Telegram Premium | ui | Settings | iOS |
| Gift Premium + badge NEW | ui | Settings | iOS |
| (search icon) | ui | collapsed Settings nav right | iOS |
| Back | ui | nav back button (Privacy, Messages, chat) | iOS |
| Blocked Users / 9 | ui / content counter | Privacy | both |
| Passcode & Face ID / Off | ui | Privacy | iOS |
| Passcode Lock / Off | ui | Privacy | Android |
| Two-Step Verification / Off | ui | Privacy | both |
| Auto-Delete Messages / Off | ui | Privacy | both |
| Automatically delete messages for everyone after a period of time in all new chats you start. | ui footer | Privacy | iOS |
| Security | ui header | Privacy | Android |
| Devices / 4 | ui / content counter | Privacy, Security section | Android |
| Review the list of devices where you are logged in to your Telegram account. | ui footer | Privacy | Android |
| PRIVACY / Privacy | ui header | Privacy | iOS / Android |
| Phone Number / Nobody | ui | Privacy | both |
| Last Seen & Online / Nobody | ui | Privacy | both |
| Profile Photos / Everybody | ui | Privacy | both |
| Bio / Everybody | ui | Privacy | both |
| Forwarded Messages / Nobody | ui | Privacy | both |
| Calls / Nobody | ui | Privacy | both |
| Groups & Channels / My Contacts | ui | Privacy | both |
| Voice Messages / Everybody (+ purple ★ on Android) | ui | Privacy | both |
| Messages / Everybody (+ purple ★ on Android) | ui | Privacy (tapped row) | both |
| NEW CHATS FROM UNKNOWN USERS / New chats from unknown users | ui header | Privacy | iOS / Android |
| Archive and Mute (toggle OFF) | ui | Privacy | both |
| Automatically archive and mute new chats, groups and channels from non-contacts. | ui footer | Privacy | both |
| AUTOMATICALLY DELETE MY ACCOUNT | ui header | Privacy (bottom, partly visible) | iOS |
| If Away For / 6 months | ui | Privacy (cut off at bottom edge) | iOS |
| Messages | ui | Messages screen title | both |
| WHO CAN SEND ME MESSAGES | ui header (no "?" on iOS) | Messages screen | iOS |
| Who can send me messages? | ui header | Messages screen | Android |
| Everybody | ui option | Messages screen | both |
| My Contacts and Premium Users | ui option | Messages screen | iOS |
| My Contacts and Premium users | ui option (lower-case "users") | Messages screen | Android |
| You can restrict incoming messages to only contacts and Premium users. | ui footer | Messages screen | both |
| What is Telegram Premium? | ui link | Messages screen | both |
| ✓ (done) | ui | action bar right after change | Android |
| ← / QR / search / ⋮ | ui icons | Settings action bar | Android |
| online | ui (presence) | Settings header (Android), chat header (both) | both |
| (camera-plus FAB) | ui | Settings | Android |
| Account | ui header | Settings | Android |
| Tap to change phone number | ui | Settings | Android |
| None | ui (empty username value) | Settings | Android |
| Username | ui | Settings | Android |
| Bio | ui | Settings | Android |
| Add a few words about yourself | ui | Settings | Android |
| Settings | ui header | Settings | Android |
| Chat Settings | ui | Settings | Android |
| (call icon), ⋮ | ui | chat header | Android |
| Subscribe to **Premium** to message **Stealth Duck**. (2 lines, bold "Premium" and "Stealth Duck.") | ui template + content name | chat empty-state card | both |
| Get Premium | ui button | chat empty-state card | both |

## 5. Assets

| type | description | animated | where | platform | source |
|---|---|---|---|---|---|
| avatar | "Stealth Duck": flat illustration of the Telegram yellow duck face (black eyes, red-orange open beak, orange neck stripe) on a purple (#8A4DFF-ish) circle | no | Settings header, chat header | both | custom content (needs image file, square PNG ≥ 640 px) |
| custom_emoji (emoji status) | Duck with a black graduation cap holding a stack of coloured books (Telegram "duck" style) | yes (custom emoji, TGS/WebM) | after name in Settings (large and collapsed nav) | both | Telegram premium custom-emoji pack; exact sticker set/document id **unknown**, must be provided |
| wallpaper | Telegram "math" doodle pattern (formulas, geometry), low-alpha dark overlay, over a 4-colour gradient (blue top-right, teal middle, green, yellow-green bottom-left) | gradient static in clip | chat background | both (identical) | Telegram built-in pattern wallpaper (exact slug/colours **unknown**, matches the old default "Math" pattern) |
| icon (Lottie) | Lock inside a white speech bubble on a darker translucent circle; shackle opens and closes | yes | chat empty-state card | both | bundled: iOS `PremiumRequired` (LottieComponent in ChatEmptyNode), Android `R.raw.large_message_lock` |
| other (effect) | Sparkle particles around "Get Premium" button | yes | chat card | both | likely app effect; **uncertain** (could be added in editing) |
| icon | Settings cell icons (Wallet, My Stories, Saved Messages, Recent Calls, Devices, Chat Folders, Notifications, Privacy, Data, Appearance, Power Saving, Language, Telegram Premium star, Gift Premium) | no | Settings | iOS | bundled |
| icon | Privacy cell icons (Blocked Users, Passcode & Face ID, Two-Step, Auto-Delete) | no | Privacy | iOS | bundled |
| icon | Outline icons (Chat Settings, Privacy lock, Notifications bell, key, timer, lock, hand, devices) | no | Settings/Privacy | Android | bundled |
| icon | Purple premium ★ next to Voice Messages and Messages | no | Privacy | Android | bundled |
| icon | Telegram "NEW" badge | no | Gift Premium row | iOS | bundled |
| other (overlay) | Tap ring (blue iOS / green Android) | yes | 3 taps | both | added in editing, to be generated by the pipeline |
| other (transition) | 3D card-flip with black background | yes | 390–449, 570–629 | both | added in editing |

## 6. Loop

- The seam is 1.915 on iOS and 1.803 on Android, so the loop is **not** perfect.
- What differs between the first and last frame:
  1. A ≈1 px vertical offset. The flip-back ends at 618, and 619–629 still drift slightly.
  2. A different emoji-status animation phase.
  3. At frame 0→1 the black rounded-corner mask pops off (diff 1.47 iOS, 0.94 Android). The comp's mask stays until 629, then the loop jumps to 0 (masked) and pops at 1.
- The scenario already returns to its start. The clip ends on the Settings root, scrolled to top, which is the start screen. The privacy value changed to "My Contacts and Premium Users" is not visible on Settings root, so the state change does not break the loop.
- Remake rules for a perfect loop:
  1. The final frame must equal frame 0 pixel-for-pixel: same scroll offset, same nav state, no mask or a mask in identical state.
  2. Do not leave mask/scale settling in the last ~10 frames. Finish the flip by about frame 615 and hold the exact frame-0 image.
  3. The emoji status must loop: freeze it, or use an animation whose cycle divides 630 frames, or render frame 0 = frame 630.
  4. Render frame 0 from the same comp state as the end, not as a separate masked frame.
  5. The status-bar time must be identical at start and end. Also, the time should not change between segments (old clip: 10:38 vs 9:41). Use a single fixed time.
  6. Re-run the scenario from a fixed seed state where Messages privacy = Everybody, so every take starts identically. The chat segment must be recorded from a second, non-Premium demo account, or from demo-mode data that renders that account's view.

## 7. iOS vs Android

- **Start:** iOS scrolls Settings (16–86) to reveal "Privacy and Security", because the large avatar header pushes it below the fold. Android holds still (2–89), since the row is already visible. The first tap is at 78 on iOS and 90 on Android.
- **Push transitions:** iOS uses a horizontal slide (107–138, 264–292, ≈30 frames). Android uses a fade/slide-up (110–121, 259–269, ≈11 frames).
- **Privacy list content:**
  - iOS top group: Blocked Users 9, Passcode & Face ID, Two-Step Verification, Auto-Delete Messages, plus the auto-delete footer.
  - Android "Security" section: Two-Step Verification, Auto-Delete Messages, Passcode Lock, Blocked Users 9, Devices 4, plus the devices footer.
  - Devices count: 3 on iOS (Settings) vs 4 on Android (Privacy).
- **Premium stars:** Android shows purple premium stars on Voice Messages and Messages. iOS does not.
- **Scroll:** iOS scrolls 162–205. Android scrolls 155–236 (longer, slower ease). The lift emphasis starts at 206 on iOS and ≈216 on Android.
- **Messages screen wording:**
  - Header: iOS "WHO CAN SEND ME MESSAGES" (caps, no "?") vs Android "Who can send me messages?".
  - Option: iOS "My Contacts and Premium Users" vs Android "My Contacts and Premium users".
  - Selection control: iOS uses checkmarks. Android uses radio buttons plus a ✓ done icon in the action bar.
- **Check change:** 362 on iOS, ≈362–371 (animated radio) on Android.
- **Tap ring colour:** blue on iOS, green on Android.
- **Status bar:** iOS has a full status bar (10:38 / 9:41). The Android status-bar area is empty.
- **Chat header:** iOS shows Back, centred title + "online", avatar on the right. Android shows ←, avatar + title + "online" on the left, call icon and ⋮. The placeholder card and wallpaper are identical.
- **Shared timing:** both clips use the same flip timings (390–437, 570–618), lock animation (482–512) and total length (630 frames).
- **Frame size:** iOS is 720×1070, Android 720×1074.

## 8. Old-design elements

- **iOS 2022–2024 look:**
  - Opaque/blurred flat nav bar with the text button "Back" and a chevron.
  - Grouped inset lists with 10 px corner cells and SF text.
  - The Settings header layout (QR left, Edit right, big avatar, collapsing into a compact title with search).
  - The settings items set. Current builds have changed items: e.g. "My Profile", "Stars", "Business", "Wallet" placement, and the "Premium"/"Gift" rows.
  - The current app (iOS 26 "liquid glass") uses glass nav-bar buttons, a different back button and different header/collapse behaviour. Exact current look: **to be confirmed in the build**.
- **iOS Messages privacy screen:** current builds add "Charge for Messages" (Stars, `Privacy.Messages.ChargeForMessages`) and possibly a "Paid" option. The visible list will be longer. The privacy list now likely includes Gifts, Birthday and other new rows (**unknown**, check in build).
- **Android:**
  - Old teal action bar and teal profile header with the camera FAB and Account/Settings sections.
  - The current Android build has a redesigned Settings/profile, a different action bar colour (blue/white theme), and a different privacy list (Security section items/order).
  - Messages privacy now also has the Stars-paid option.
  - Exact current visuals: **unknown until recorded**.
- **Chat header:** in current apps, Premium users' emoji status shows in the chat title. The old clip shows none. Empty-state card styling, Lottie and wallpaper defaults may have changed (current default wallpaper may differ).
- **Status bar:** iOS time 10:38 / 9:41 mixed. Android status bar is empty (old crop). The new requirement is a standard status bar.
- **Edit effects:** the tap ring, row "lift" and 3D flip are all editing effects, not app UI. They must be recreated in the pipeline or replaced (e.g., by a cross-fade or a real account switch).

## 9. Demo-mode requirements

- **Account A "Stealth Duck":**
  - Premium = true. Phone +888 0600 6659. No username; Android shows "None".
  - No bio. Avatar = duck image. Emoji status = graduation-cap duck custom emoji (document must be available offline).
  - Presence "online".
- **Privacy seed (A):**
  - Phone Number Nobody, Last Seen Nobody, Profile Photos Everybody, Bio Everybody.
  - Forwarded Messages Nobody, Calls Nobody, Groups & Channels My Contacts, Voice Messages Everybody.
  - Messages = Everybody (must reset before every take).
  - Archive and Mute OFF. Account TTL 6 months. Blocked users count 9. Devices 3 (iOS) / 4 (Android). Passcode off, 2FA off, auto-delete off.
  - Power Saving Off, Language English.
- **Server gates offline:**
  - The new-noncontact-peers-require-premium setting must be selectable (Premium user, so no toast).
  - Privacy updates must succeed locally, with no network round-trip and no spinner.
  - Account "Stealth Duck" must show in Settings with all rows (Wallet, My Stories, Gift Premium NEW badge, if they still exist).
- **Chat segment (viewer B):**
  - A non-Premium account (or a demo-mode override) opens the private chat with Stealth Duck.
  - That chat is empty. The user flag "contact_require_premium" is true and the viewer is not a contact, so the app renders the "Subscribe to Premium to message Stealth Duck." empty state with Get Premium.
  - No input panel is visible in the top crop. Note: the input panel is replaced by a premium-required panel in current apps, which is fine off-screen.
  - Wallpaper: the gradient math pattern, set offline.
  - Lock Lottie should autoplay once, about 0.7 s after the screen appears (iOS: autoplay; Android: plays on click/appear; script `setProgress(0)` + play if needed).
- **Scripted interactions (60 fps):**
  1. iOS only: drag-scroll Settings at 0.27 s, ending ≈1.43 s.
  2. Tap "Privacy and Security": ring ≈1.30 s, touch-up ≈1.65 s (iOS); ≈1.50/1.75 s (Android).
  3. Drag-scroll the Privacy list: 2.70–3.42 s iOS, 2.58–3.93 s Android. Stop with the "Messages" row at the same screen position as the original (row centre ≈ y 0.59 of the frame on iOS, ≈ y 0.67 on Android).
  4. Optional emphasis "lift" on the Messages row: 3.43–4.25 s.
  5. Tap "Messages": ring 3.98 s, select ≈4.33 s, push 4.35 s (iOS) / 4.32 s (Android).
  6. Tap "My Contacts and Premium Users": ring 5.68 s, selection at 6.03 s.
  7. Hold, then switch to the chat view at 6.50 s (flip or cut) and hold until 9.50 s.
  8. Return to Settings top by 10.25 s and hold the identical first frame.
- **Network:** nothing may load from network (avatars, emoji status, wallpaper, Lottie, premium config).

## 10. Localization

**UI strings (language pack):**
- Settings rows:
  - iOS keys: `PeerInfo.ChangeEmojiStatus`, `Settings.ChangeProfilePhoto`, `Settings.SetUsername`, Wallet (key TBD), `Settings.MyStories`, `Settings.SavedMessages`, `CallSettings.RecentCalls`, `Settings.Devices`, `Settings.ChatFolders`, `Settings.NotificationsAndSounds`, `Settings.PrivacySettings`, `Settings.ChatSettings` (Data and Storage), `Settings.Appearance`, `Settings.PowerSaving`, `Settings.AppLanguage`, `Settings.Premium`, `PeerInfo.GiftPremium`, `Settings.New`, `Common.Edit`, `Common.Back`.
  - Android keys: `Account`, `TapToChangePhone`, `UsernameEmpty`, `Username`, `UserBio`, `UserBioDetail`, `Settings`, `ChatSettings`, `PrivacySettings`, `NotificationsAndSounds`.
- Privacy screen:
  - iOS keys: `Settings.BlockedUsers`, `PrivacySettings.PasscodeAndFaceId`, `PrivacySettings.TwoStepAuth`, `Settings.AutoDeleteTitle`, `Settings.AutoDeleteInfo`, `PrivacySettings.PrivacyTitle`, `Privacy.Forwards`, `Privacy.VoiceMessages`, `Settings.Privacy.Messages`, `Settings.Privacy.Messages.ValueEveryone`, `PrivacySettings.AutoArchiveTitle`, `PrivacySettings.AutoArchive`, `PrivacySettings.AutoArchiveInfo`, `PrivacySettings.DeleteAccountIfAwayFor`, values Nobody/Everybody/My Contacts/Off.
  - Android keys: `SecurityTitle`, `TwoStepVerification`, `AutoDeleteMessages`, `Passcode`, `BlockedUsers`, `Devices`, `PrivacyTitle`, `PrivacyPhone`, `PrivacyLastSeen`, `PrivacyForwards`, `PrivacyVoiceMessages`, `PrivacyMessages`, `NewChatsFromNonContacts`, `ArchiveAndMute`, `ArchiveAndMuteInfo`, `LastSeenEverybody`, `LastSeenNobody`, `LastSeenContacts`.
- Messages screen:
  - iOS keys: `Privacy.Messages.Title`, `Privacy.Messages.SectionTitle`, `Privacy.Messages.ValueEveryone`, `Privacy.Messages.ValueContactsAndPremium`, `Privacy.Messages.SectionFooter`, `Privacy.Messages.PremiumInfoFooter`.
  - Android keys: `PrivacyMessagesTitle`, `PrivacyMessagesContactsAndPremium`, `PrivacyMessagesInfo`.
- Chat:
  - iOS keys: `Chat.EmptyStateMessagingRestrictedToPremium.Text` ("Subscribe to **Premium**\nto message **%@**."), `Chat.EmptyStateMessagingRestrictedToPremium.Action` ("Get Premium"), `Presence.online`.
  - Android keys: `MessageLockedPremium`, `MessagePremiumUnlock`, `Online`.
- Status bar time: fixed, not localized (use one value).

**Content strings (profile data, per language):**
- Display name "Stealth Duck". It appears in the Settings header, collapsed nav title, chat title and inside the placeholder sentence. It must be translated/transliterated per language.
- Phone "+888 0600 6659" stays (fictional number format).
- Emoji status is language-neutral.

**Length/timing notes:**
- Long translations of "Privacy and Security", "My Contacts and Premium Users", the two footers and the placeholder sentence can wrap to extra lines. Wrapping shifts rows: it changes the scroll distance needed to bring "Messages" to its target position and the tap targets' y. So scroll amount and tap coordinates must be computed from the actual row frames per language, not hard-coded.
- The placeholder sentence embeds the name. Long names wrap to 3 lines and grow the card.
- In right-to-left languages, chevrons/back buttons and the iOS push direction mirror. Taps on value-side positions must be mirrored.

## 11. Verification

Independent check against frames, motion.csv, seam.txt and ffprobe of both originals.

**Checked**
- ffprobe: iOS 720×1070, Android 720×1074, 60/1 fps, 630 frames each, 10.500 s. Matches.
- Seam: iOS 1.91525, Android 1.80265. Matches; loop not clean.
- Motion onsets (>0.3 after ≥10 quiet frames). iOS: 16, 162, 341, 390, 480, 570. Android: 90, 155, 341, 390, 480, 570. Frame 1 (mask pop, 1.47 / 0.94) is the first diff row. Every onset falls within ±6 frames of a timeline row. Onset 480 on both platforms is an H.264 keyframe pulse (keyframes every 60 frames: 0, 60 … 600; smaller pulses at 300 and 540), not a content event. It sits next to the lock row (482), so it is "explained", but by encoding. Every timeline row with motion has motion in the csv. The lock Lottie and the ring fade-outs are below threshold, as stated.
- Strings, iOS frames 6, 90, 150, 234, 318, 498 (plus 30, 48, first, last): every visible string matches the table verbatim. That covers Settings rows, values (3, Off, English, NEW), Privacy rows and values, the footers, both headers, "WHO CAN SEND ME MESSAGES", both options, the Messages footer, the link, the chat title, "online", the placeholder and "Get Premium". The status bar shows 10:38 in Settings/Privacy/Messages and 9:41 in the chat.
- Strings, Android frames 6, 138, 234, 330, 384, 498: all match. That covers Account / Tap to change phone number / None / Username / Bio / Add a few words about yourself / Settings / Chat Settings; Security rows (Off, 9, Devices 4), the devices footer, Privacy, the ★ on Voice Messages and Messages, "New chats from unknown users", "Who can send me messages?" and "My Contacts and Premium users" (lower-case u). The ✓ done icon is visible at 384.
- Region: top on both. iOS has a standard status bar. Android's teal status-bar area is empty. Light theme on both.
- Tap rings: iOS blue, Android green. Centres match the rows (iOS ≈(360,512), ≈(372,630), ≈(360,396); Android ≈(360,960), ≈(372,708), ≈(360,368)).
- Assets: avatar, emoji status, math-pattern gradient wallpaper, lock Lottie, sparkles, Android ★ and icons, iOS NEW badge, ring, flip. Nothing extra found. Note: in the iOS chat segment the header avatar is partly cut at the right frame edge (the comp is slightly offset/zoomed), so match the current layout rather than this crop.
- iOS vs Android differences: spot-checked. The scroll on iOS Settings versus none on Android, the Privacy list order, Devices 3 vs 4, the stars, the header and option wording, checkmark vs radio + ✓, the chat header layouts and the ring colours all hold.

**Wrong → corrected**
1. The Messages-row stop position was "y≈410" on both platforms (and "≈ y 0.39" in section 9). Frames 234/246 show the row centre at y≈630 on iOS (≈0.59) and y≈724 on Android (≈0.67), consistent with the ring centres. Corrected in the iOS row 12, Android row 9 and section 9 step 3.
2. iOS push to Messages: the push actually starts at 261 (diff 5.09, sliding by 262–263), not 264. Row 16 now ends at 260, row 17 starts at 261, and section 9's push time is 4.35 s.
3. The lock row said the motion was only "below threshold". It now also says the 480 spike is a keyframe pulse and the shackle first moves at ≈483. The Android row is annotated the same way.
- Minor, not changed: the Android pushes start ≈112 and ≈261 by eye (table: 110 / 259). That is within the stated ±2 frame tolerance.

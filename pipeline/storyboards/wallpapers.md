# Storyboard: wallpapers (Telegram Premium paywall feature demo)

Sources: `premium_promo_videos/ios/wallpapers.mp4`, `premium_promo_videos/android/wallpapers.mp4` (60 fps). All frame numbers are SOURCE frame indices (0-based). Times are frame/60.

## 1. Summary

The clip demonstrates the Premium feature "wallpapers for both sides": setting a custom wallpaper in a private chat that is applied for you AND your chat partner. Starting in a chat with "Alicia" (green default-pattern wallpaper, a photo of Paris, two text messages and an animated pixel "LOL" sticker), the user opens the wallpaper entry point (iOS: tap the chat title, which opens the profile, then "more" and "Change Wallpaper". Android: the ⋮ menu, then "Set Wallpaper"). The "Select Theme" carousel opens and scrolls through the chat themes, live-previewing each one. The user then taps "Choose Wallpaper from Photos/Gallery", picks an Eiffel Tower photo, switches the preview to dark mode, drags the dimming/brightness slider out and back, watches the lock icon on "Apply for Me and Alicia" unlock and dissolve, and taps that button. Back in the chat, a "Setting new wallpaper..." service message uploads to 100%, the photo becomes the chat background and the message changes to "You set a new wallpaper for Alicia and you.". Alicia answers with an animated ❤️‍🔥 that plays a full-screen effect. The viewer should notice three things: any photo can be the chat background, it can be tuned (dark mode, dimming), and with Premium it is applied for both people ("Apply for Me and Alicia", which unlocks).

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 15.500 s |
| frame count | 930 (0–929) |
| fps | 60 |
| region | TOP of the phone screen (status bar → nav bar → chat; input bar visible at the bottom because the chat is the full height of the crop) |
| status bar | visible: "9:41" at left; cellular bars, Wi-Fi, full battery at right. Black text on a light background. During the wallpaper preview (frames ~340–660) the status bar area is black with white text, because the preview is an iOS page-sheet and the screen behind it shows black. |
| theme | light (the wallpaper preview is switched to its dark variant from frame ~400 to frame ~660) |
| seam (first vs last) | 3.65326 |
| loop clean | no (the editor's crossfade back to the start is not finished at the last frame. A faint ghost of "online" under the subtitle and a slight wallpaper difference remain.) |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 |
| duration | 14.500 s |
| frame count | 870 (0–869) |
| fps | 60 |
| region | TOP of the phone screen (status-bar band → action bar → chat; input bar visible at the bottom) |
| status bar | the band exists (~45 px at the top, filled with the action-bar colour) but it is EMPTY: no clock and no icons. The remake needs a standard status bar here. |
| theme | light (the wallpaper preview is switched to its dark variant from ~340 to ~600) |
| seam | 1.9952 |
| loop clean | no (the crossfade back is almost done but not completed) |

PLACEMENT FACT confirmed: both clips show the top part of the phone screen.

## 3. Timeline

Tap indicator style in both clips: a translucent pale-blue/white ring (~90–140 px across on the 720 px canvas). It appears at touch-down, grows, holds, then shrinks before release (the shrink is the small motion bump ~8 frames before each tap row ends, e.g. iOS 91–98, 141–149, 391–398). The ring frames below go from touch-down to release; the fading ring stays faintly visible for another ~6–15 frames, overlapping the start of the next transition (verified: iOS 300–306, 408–414, 660–676; Android 42–54, 90–98, 240–252, 348–354, 600–612).

### iOS
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 39 | 40 | Chat with Alicia, static UI. The LOL sticker animates: its letters break into pixels and reassemble into a pixel laughing face with blue tear pixels. | no | LOL sticker (animated) |
| 2 | 40 | 0.67 | 59 | 20 | Tap on the nav-bar title "Alicia / last seen just now" | yes, ring on the title (centre-top) | ring, sticker |
| 3 | 60 | 1.00 | 80 | 21 | Push transition to Alicia's profile. The chat slides left with parallax and the profile slides in from the right. Purple profile header with heart pattern. | no | whole screen |
| 4 | 80 | 1.33 | 100 | 21 | Tap on the "more" (•••) action button (ring shrink/release ~91–100, fades out over the menu ~101–110) | yes, ring on "more" (right-most of 4 header buttons) | ring |
| 5 | 101 | 1.68 | 121 | 21 | Context menu fades and scales in below "more": Change Wallpaper / Start Secret Chat / Share Contact / Enable Auto-Delete / Clear Messages. The profile behind dims slightly. | no | menu |
| 6 | 122 | 2.03 | 129 | 8 | hold | no | – |
| 7 | 130 | 2.17 | 154 | 25 | Tap on "Change Wallpaper" (ring shrink/release ~141–150) | yes, ring on the "Change Wallpaper" row | ring, row highlight |
| 8 | 155 | 2.58 | 175 | 21 | Pop transition. The profile slides out to the right and reveals the chat, with the "Select Theme" sheet coming up from the bottom. The chat is scrolled so the photo message sits at the top. | no | whole screen, sheet |
| 9 | 176 | 2.93 | 184 | 9 | hold on Select Theme (🏠 green theme selected) | no | – |
| 10 | 185 | 3.08 | 250 | 66 | The theme carousel (3D-curved cells) scrolls left. The selection frame follows the centre cell and each theme is previewed live (wallpaper pattern and gradient, bubble colours, accent colour of Cancel, moon icon and link). Order of centred cells: 🏠 (green) → 💜 (pink-purple, ~204) → 💎 (blue-purple, ~212) → 🎄 (orange-yellow, ~216–220) → ⛄ (blue, ~228) → 🐥 (green, ~240) → 🏠 (~264). The live preview lags the carousel: while 🐥 and then 🏠 are centred (~246–270) the chat shows a pink-lilac preview, and the green 🏠 wallpaper only returns at ~276. The emoji of the selected (framed) cell is drawn larger than the others (animated emoji in the selected cell). | no | carousel, wallpaper, bubbles, accent colours |
| 11 | 251 | 4.18 | 299 | 49 | The carousel settles on 🏠 (selected, blue frame). Over "Choose Wallpaper from Photos" a left-to-right "bold sweep" runs (the font weight changes letter by letter, then returns). Probably an editor effect, not app behaviour (unknown). | – | carousel deceleration, link text |
| 12 | 278 | 4.63 | 299 | 22 | Tap on "Choose Wallpaper from Photos" | yes, ring on the link (bottom centre) | ring |
| 13 | 300 | 5.00 | 320 | 21 | The "Choose Background" sheet slides up over the chat (3-column photo grid, search icon, Cancel) | no | sheet |
| 14 | 320 | 5.33 | 339 | 20 | Tap on the Eiffel-Tower-with-red-flowers photo (column 2, row 2) | yes, ring on that cell | ring |
| 15 | 340 | 5.67 | 360 | 21 | The wallpaper preview opens: the cell expands into a full page-sheet card. The status bar area turns black and the card stack edge shows at the top. | no | preview card |
| 16 | 361 | 6.02 | 379 | 19 | hold on the light preview (2 sample bubbles, Blurred/Motion, 2 buttons) | no | – |
| 17 | 380 | 6.33 | 399 | 20 | Tap on the moon (day/night) button at top-right of the preview (ring shrink/release ~391–399; faint ring until ~414) | yes, ring on the moon icon | ring |
| 18 | 400 | 6.67 | 420 | 21 | Switch to dark preview. The moon morphs to a sun. The incoming bubble turns dark grey and the outgoing one blue. A brightness slider (sun icons at both ends) fades in between Blurred/Motion and "Apply For This Chat", and the controls shift up. The wallpaper darkens. | no | bubbles, icon, slider, layout |
| 19 | 421 | 7.02 | 437 | 17 | hold | no | – |
| 20 | 438 | 7.30 | 535 | 98 | Drag on the brightness slider. The ring lands on the thumb (~65% of the track), drags left to ~35% (frames ~480–500; wallpaper visibly darker), then back right to the starting position (~525). Release ~535. | yes, ring on the slider thumb, moving with it | ring, slider fill, wallpaper brightness |
| 21 | 536 | 8.93 | 543 | 8 | hold | no | – |
| 22 | 544 | 9.07 | 630 | 87 | Unlock animation on "Apply for Me and Alicia". The lock shackle opens (~544–560). The button outline/glow lights up (~562–572). The lock disintegrates into white particles that drift left (~574–600). The label slides left to centre and turns bold with a highlighted outline (~588–612), then goes back to regular weight (~620–630). Unknown whether this is app behaviour or a post-production effect; it is not standard app behaviour. | no | lock icon, particles, button outline, label |
| 23 | 631 | 10.52 | 637 | 7 | hold | no | – |
| 24 | 638 | 10.63 | 659 | 22 | Tap on "Apply for Me and Alicia" (the ring keeps fading over the dismiss transition until ~676) | yes, ring on that button (bottom) | ring |
| 25 | 660 | 11.00 | 680 | 21 | The preview sheet dismisses. The wallpaper image shrinks into the chat as a service message (rounded square → circle thumbnail with a ✕ progress ring, "Setting new wallpaper..."). The chat is scrolled up so this message sits below the LOL sticker. | no | sheet, thumbnail, chat |
| 26 | 681 | 11.35 | 716 | 36 | Upload progress: the percentage rolls up to 100 % and the progress ring fills | no | percent digits, ring, LOL sticker |
| 27 | 717 | 11.95 | 733 | 17 | The new wallpaper (Eiffel photo) crossfades in behind the messages. The header subtitle crossfades "last seen just now" → "online" (~724–732). ✕ → check mark. Text → "You set a new wallpaper for Alicia and you." | no | wallpaper, subtitle, service message |
| 28 | 734 | 12.23 | 739 | 6 | hold | no | – |
| 29 | 740 | 12.33 | 760 | 21 | The chat scrolls up as Alicia's incoming ❤️‍🔥 animated emoji appears bottom-left. The check mark on the service thumbnail shrinks away (~746–764). | no | chat content, emoji, check |
| 30 | 760 | 12.67 | 895 | 136 | ❤️‍🔥 plays: the heart catches fire. A full-screen effect sends flaming hearts and sparks across the screen and over the input bar. The LOL sticker, half under the nav bar, keeps animating. | no | emoji, full-screen effect, sticker |
| 31 | 896 | 14.93 | 909 | 14 | hold on the final state (static ❤️‍🔥, LOL at top, service message, photo wallpaper, "online") | no | – |
| 32 | 910 | 15.17 | 929 | 20 | Editor rewind to the start. The chat scrolls back down (910–922: service message and heart leave at the bottom, original messages return) and the wallpaper and subtitle crossfade back to green and "last seen just now" (916–929). Not finished at 929. | no | content, wallpaper, subtitle |

### Android
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 17 | 18 | Chat with Alicia, static UI. The LOL sticker animates (as on iOS). | no | sticker |
| 2 | 18 | 0.30 | 40 | 23 | Tap on ⋮ (overflow) in the action bar (ring fades out behind the opening menu until ~54) | yes, ring on ⋮ (top-right) | ring |
| 3 | 40 | 0.67 | 48 | 9 | The popup menu expands from the top-right: Mute ›, Video Call, Search, Set Wallpaper, Clear History, Delete chat | no | menu |
| 4 | 49 | 0.82 | 71 | 23 | hold (menu open) | no | sticker |
| 5 | 72 | 1.20 | 92 | 21 | Tap on "Set Wallpaper" (ring visible until ~98) | yes, ring on the "Set Wallpaper" row, then a row ripple (88–96) | ring, ripple |
| 6 | 93 | 1.55 | 118 | 26 | The menu fades out and the "Select theme" bottom sheet slides up (fast 93–100, then decelerates to 118) | no | menu, sheet |
| 7 | 119 | 1.98 | 123 | 5 | hold (🏠 selected) | no | – |
| 8 | 124 | 2.07 | 215 | 92 | The theme carousel scrolls left and the centred theme is previewed live. The action-bar colour, wallpaper, bubbles and accent colour all change. Centred cell / preview (verified on frames): 🏠 → 💜 (~144, purple bar, pink wallpaper) → 💎 (passes ~150) → 🎄 (~156, green bar, orange-yellow wallpaper) → ⛄ (~168, blue-grey bar, blue wallpaper) → 🐥 (~180, blue-grey bar, green wallpaper) → 🐥/🏠 (~192–204, mauve bar, pink-lilac wallpaper: preview lags, as on iOS) → 🏠 (~216, blue bar, green wallpaper). The selected cell's emoji is drawn larger. | no | carousel, action bar, wallpaper, bubbles, accent |
| 9 | 200 | 3.33 | 238 | 39 | The carousel settles on 🏠. A "bold sweep" runs over "Choose Wallpaper from Gallery" (as on iOS). | – | link text |
| 10 | 220 | 3.67 | 239 | 20 | Tap on "Choose Wallpaper from Gallery" | yes, ring on the link (bottom centre) | ring |
| 11 | 240 | 4.00 | 269 | 30 | The "Choose background" sheet slides up over the theme sheet and the chat/action bar dims | no | sheet, dim |
| 12 | 260 | 4.33 | 279 | 20 | Tap on the Eiffel photo (column 2, row 2) | yes, ring on that cell | ring |
| 13 | 280 | 4.67 | 300 | 21 | The preview zooms open from the cell into the full-screen "Wallpaper" screen (action bar "← Wallpaper", moon icon) | no | preview |
| 14 | 301 | 5.02 | 317 | 17 | hold on the light preview | no | – |
| 15 | 318 | 5.30 | 339 | 22 | Tap on the moon icon (top-right) | yes, ring on the moon | ring |
| 16 | 340 | 5.67 | 360 | 21 | Dark preview. The action bar turns dark navy and the moon morphs to a sun. The incoming bubble turns dark, the outgoing one periwinkle blue. A "Dimming 30%" slider pill slides in under the action bar. | no | bar colour, icon, bubbles, slider |
| 17 | 361 | 6.02 | 377 | 17 | hold | no | – |
| 18 | 378 | 6.30 | 470 | 93 | Drag on the Dimming slider. The ring lands on the handle (~384), drags right to 70 % (~420–436; wallpaper darker), then back left to 30 % (~460). Release ~470. The label shows intermediate values (40 %, 50 %, ... 70 %). | yes, ring on the slider handle, moving with it | ring, slider fill, %, wallpaper dimming |
| 19 | 471 | 7.85 | 487 | 17 | hold | no | – |
| 20 | 488 | 8.13 | 555 | 68 | Unlock animation on "Apply for Me and Alicia". The shackle opens (~488), the button glows (~506–512), the lock dissolves into particles drifting left (~518–536), and the label shifts to centre, goes bold (~524–548), then regular (~554). Same effect as iOS. | no | lock, particles, glow, label |
| 21 | 556 | 9.27 | 577 | 22 | hold | no | – |
| 22 | 578 | 9.63 | 599 | 22 | Tap on "Apply for Me and Alicia" (ring still fading over the return to chat until ~612) | yes, ring on that button | ring |
| 23 | 600 | 10.00 | 620 | 21 | The preview closes and the thumbnail flies into the chat as the "Setting new wallpaper..." service message (circle thumbnail with ✕ progress). The chat is scrolled up and the action bar returns to blue. | no | screen, thumbnail |
| 24 | 621 | 10.35 | 656 | 36 | Progress rises to 100 % | no | digits, ring, sticker |
| 25 | 657 | 10.95 | 669 | 13 | The wallpaper crossfades to the Eiffel photo. ✕ → check mark. Text → "You set a new wallpaper for Alicia and you." | no | wallpaper, service message |
| 26 | 670 | 11.17 | 689 | 20 | hold (check mark fades, sticker animates) | no | check, sticker |
| 27 | 690 | 11.50 | 705 | 16 | The chat scrolls up and Alicia's ❤️‍🔥 animated emoji arrives bottom-left | no | content, emoji |
| 28 | 705 | 11.75 | 839 | 135 | ❤️‍🔥 animation plus full-screen fire-hearts effect | no | emoji, effect, sticker |
| 29 | 840 | 14.00 | 869 | 30 | Editor rewind. The content scrolls back down (840–852) and the wallpaper crossfades back to green (852–869). Not finished at 869. | no | content, wallpaper |

## 4. Screens & UI

Screens, iOS: Chat → Profile (Alicia) → Profile + context menu → Chat + "Select Theme" sheet → "Choose Background" sheet → wallpaper preview sheet (light → dark) → Chat with service message + new wallpaper.
Screens, Android: Chat → Chat + overflow menu → Chat + "Select theme" sheet → "Choose background" sheet → "Wallpaper" preview screen (light → dark) → Chat with service message + new wallpaper.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (status bar) | status bar clock | iOS |
| Back | ui | chat nav bar, left (with chevron) | iOS |
| Alicia | content (name) | chat title; profile name; Android action bar | both |
| (Premium star badge after the name) | ui | blue star on iOS chat title; white star on iOS profile; light star on the Android bar | both |
| last seen just now | ui | chat subtitle (start) and profile subtitle | iOS |
| online | ui | chat subtitle (whole clip on Android; from ~frame 728 on iOS) | both |
| Just landed in Paris 🇫🇷 | content | caption of incoming photo message | both |
| What's first, The Louvre? | content | outgoing message | both |
| Probably croissants 😋 | content | incoming message | both |
| 9:41 | content/ui (message time) | all message timestamps | iOS |
| 10:09 | content/ui (message time) | all message timestamps | Android |
| ✓✓ (read checks) | ui | outgoing messages | both |
| Message | ui | input placeholder | both |
| Edit | ui | profile nav, right | iOS |
| call / mute / search / more | ui | profile action buttons (lowercase) | iOS |
| username | ui | profile info row label | iOS |
| @moon | content | username value | iOS |
| phone | ui | profile row label | iOS |
| +888 0123 4568 | content | phone value | iOS |
| bio | ui | profile row label | iOS |
| 25 y.o. photographer from Rome | content | bio value | iOS |
| Posts / Media / Files / Voice / Links / GIFs | ui | profile media tabs | iOS |
| Change Wallpaper | ui | profile "more" menu item 1 (brush icon) | iOS |
| Start Secret Chat | ui | menu item 2 (lock icon) | iOS |
| Share Contact | ui | menu item 3 (share arrow) | iOS |
| Enable Auto-Delete | ui | menu item 4 (timer icon) | iOS |
| Clear Messages | ui | menu item 5 (bubble-x icon) | iOS |
| Mute (›) | ui | overflow menu item 1 | Android |
| Video Call | ui | overflow menu item 2 | Android |
| Search | ui | overflow menu item 3 | Android |
| Set Wallpaper | ui | overflow menu item 4 (brush icon) | Android |
| Clear History | ui | overflow menu item 5 | Android |
| Delete chat | ui | overflow menu item 6 | Android |
| Cancel | ui | theme sheet left; Choose Background left; preview top-left | iOS |
| Select Theme | ui | theme sheet title | iOS |
| Select theme | ui | theme sheet title | Android |
| (moon + sparkles icon) | ui | theme sheet top-right (night toggle, not tapped) | both |
| Choose Wallpaper from Photos | ui | theme sheet link | iOS |
| Choose Wallpaper from Gallery | ui | theme sheet link | Android |
| Choose Background | ui | gallery sheet title (with search icon) | iOS |
| Choose background | ui | gallery sheet title | Android |
| Set a Color as Background | ui | gallery sheet bottom link | iOS |
| Set a Color as Wallpaper | ui | gallery sheet bottom link | Android |
| Wallpaper | ui | preview action-bar title | Android |
| Alicia will be able to apply this wallpaper | ui (name substituted) | preview service pill ("Alicia" bold on iOS) | both |
| Apply the wallpaper in this chat. | ui (preview sample) | preview incoming sample bubble (with period) | iOS |
| Apply the wallpaper in this chat | ui | same (no period) | Android |
| Enjoy the view. | ui | preview outgoing sample bubble | iOS |
| Woo-hoo! Thanks | ui | preview outgoing sample bubble | Android |
| Blurred | ui | preview checkbox pill | both |
| Motion | ui | preview checkbox pill | both |
| Apply For This Chat | ui | preview button 1 | iOS |
| Apply for Me | ui | preview button 1 | Android |
| Apply for Me and Alicia | ui (name substituted) | preview button 2 (lock icon, later unlocked) | both |
| Dimming | ui | dark preview slider label | Android |
| 30% (… 70% … 30%) | ui | dimming value | Android |
| (sun icons at both ends of the brightness slider; "adjust" sliders icon and moon/sun icon top-right) | ui | dark preview | iOS |
| Setting new wallpaper... | ui | service message during upload | both |
| 0 % … 100 % | ui | upload percentage | both |
| You set a new wallpaper for Alicia and you. | ui (name substituted) | service message after upload | both |

Theme carousel cells show emoji only (no text): 🌷, 👨‍🏫, 🏠, 💜, 💎, 🎄, ⛄, 🐥, 🏠, 💜, 👨‍🏫(partly seen). Each cell is a mini chat (2 bubbles) on the theme gradient.

## 5. Assets

| type | description | animated | where used | platform | origin |
|---|---|---|---|---|---|
| avatar | Young woman with long auburn/brown hair, light skin, looking right-up, on a teal/cyan background. Real photo. | no | chat header (iOS right, Android left), profile header | both | custom content |
| photo | Paris rooftops at sunset with the Eiffel Tower left of centre, pink/orange clouds (landscape ~16:9) | no | incoming photo message "Just landed in Paris 🇫🇷" | both | custom content |
| photo / wallpaper | Eiffel Tower seen from below, blurred red oleander flowers in the foreground (upper left), green trees at the bottom, pale overcast sky (portrait) | no | gallery cell (col 2, row 2), preview, new chat wallpaper, service-message thumbnail | both | custom content (needs to be in the device photo library) |
| photos | Other gallery grid photos: desert dune at sunset; hand on piano keys; night sky with Joshua tree; pink dahlia close-up; tree bark with green bokeh; futuristic white tunnel/escalator; hand holding a cake slice with coffee; lifeguard tower on a beach at sunset; partial 4th row (dried grass/plants, a light interior, palm trees) | no | "Choose Background" grid | both | custom content (device gallery) |
| sticker | Pixel-art 3D "LOL" in orange/yellow. Animates: the letters scatter into pixels and become a pixel laughing face with blue tear pixels, then back to "LOL". Pack unknown. | yes (TGS/Lottie presumably) | chat, below "Probably croissants", right-aligned = outgoing (sent by the user, no timestamp visible) | both | Telegram sticker pack (third-party, unknown) |
| animated emoji | ❤️‍🔥 heart on fire (Telegram animated emoji), large single-emoji message from Alicia, plus its full-screen interaction effect (flaming hearts, sparks) | yes | bottom-left after the wallpaper is applied | both | Telegram bundled/server animated emoji + effect |
| emoji | 🇫🇷 flag, 😋 face savoring food | no (static in text) | message texts | both | system/Apple emoji (iOS), Telegram/Apple-style emoji on Android |
| wallpaper | Default green gradient (yellow-green to green) with the Telegram doodle pattern (cats, cameras, dinosaur, cups…) | no | initial chat background (🏠 theme / default) | both | Telegram bundled |
| wallpapers/themes | Chat themes 🌷 👨‍🏫 🏠 💜 💎 🎄 ⛄ 🐥 with gradient + pattern wallpapers | no (gradient animation unknown) | Select Theme carousel and chat preview | both | Telegram server chat themes (need offline caching) |
| profile background | Purple profile colour with a repeated 💜 heart emoji pattern behind the avatar (Premium profile colour + background emoji) | no | iOS profile header | iOS | Telegram Premium profile colour/emoji pattern (custom emoji pack) |
| icons | QR-code icon (iOS profile username row, right); Premium star badge; brush (wallpaper); lock; share; timer; bubble-x; mute speaker; video camera; search; trash; broom; moon/sparkles; moon; sun; adjust sliders; ✕ and ✓ progress icons; paperclip; mic; sticker/smiley; phone; ⋮; back arrow/chevron | some (moon→sun morph, lock unlock) | throughout | both | app bundled |
| animated emoji | Theme-cell emoji 🌷 👨‍🏫 🏠 💜 💎 🎄 ⛄ 🐥: small static in unselected cells, larger (animated) in the selected cell | yes (selected cell) | Select Theme carousel | both | Telegram server chat themes (emoticon of each theme) |
| effect | Lock unlock → particle dissolve on the button | yes | preview button 2 | both | unknown (probably custom / post) |
| effect | Tap indicator rings | yes | every tap | both | custom overlay |

## 6. Loop

- iOS seam 3.65 (not clean); Android seam 1.995 (not clean). In both, the last frame is mid-crossfade from the final state back to the start state. The editor faked the return (rewind scroll + wallpaper crossfade). On iOS, residual "online" text ghosts under "last seen just now" in the last frame.
- Start state (both): chat with the green default/🏠 wallpaper, 3 messages + LOL sticker at the bottom; subtitle iOS "last seen just now", Android "online"; LOL sticker at its "LOL" pose.
- End state in the original: photo wallpaper, chat scrolled up with "You set a new wallpaper…" service message and ❤️‍🔥.
- For a perfect remake loop, the final frames must equal frame 0. Options:
  1. (Recommended) After the ❤️‍🔥 effect, the scenario deterministically restores the start state inside the demo build: remove the service message and the ❤️‍🔥 message, reset the wallpaper to the original theme, and scroll back. Do it as a scripted crossfade that finishes at least 1 frame before the end, then hold the start frame. Also make the LOL sticker's frame at the end equal its frame 0 (sticker animation timing must be phase-locked to the clip length, or the sticker must be at the first frame of its animation in both).
  2. Alternatively, record the end state and crossfade into the start in post. The crossfade must COMPLETE on the last frame (last frame == first frame minus one step), with the sticker phase matched.
- On iOS, the subtitle "last seen just now" → "online" change must also be reverted, or kept constant ("online" whole clip, as on Android).

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| entry point | tap chat title → profile → "more" → "Change Wallpaper" (3 taps, 2 screen transitions) | ⋮ → "Set Wallpaper" (2 taps) |
| duration | 15.5 s / 930 f | 14.5 s / 870 f |
| status bar | visible 9:41 | empty band |
| subtitle | "last seen just now" → "online" at ~728 | "online" throughout |
| message time | 9:41 | 10:09 |
| theme sheet title / link | "Select Theme" / "Choose Wallpaper from Photos" + Cancel | "Select theme" / "Choose Wallpaper from Gallery", no Cancel |
| gallery sheet | "Choose Background", Cancel, search icon, "Set a Color as Background" | "Choose background", "Set a Color as Wallpaper" |
| preview | page-sheet card with Cancel, adjust + moon buttons; bubbles "Apply the wallpaper in this chat." / "Enjoy the view."; buttons "Apply For This Chat" / "Apply for Me and Alicia" | full screen "← Wallpaper" with moon; bubbles "Apply the wallpaper in this chat" / "Woo-hoo! Thanks"; buttons "Apply for Me" / "Apply for Me and Alicia" |
| dark-mode control | brightness slider (sun–sun) inline above the buttons, dragged LEFT and back | "Dimming 30%" pill under the action bar, dragged RIGHT to 70 % and back |
| theme carousel | 185–299 | 124–238; the action-bar colour also changes per theme |
| timings (start of major beats) | profile 60; menu 101; theme sheet 155; gallery 300; preview 340; dark 400; slider 438; unlock 544; apply tap 638; back to chat 660; applied 717; heart 740; rewind 910 | menu 40; theme sheet 93; gallery 240; preview 280; dark 340; slider 378; unlock 488; apply tap 578; back to chat 600; applied 657; heart 690; rewind 840 |
| profile screen | shown (purple header, username/phone/bio) | not shown |

## 8. Old-design elements

- iOS: classic opaque light nav bar with a text "Back" + chevron, title + subtitle, round avatar at right. Current iOS (Liquid Glass era) uses glass capsule buttons/floating bars; verify in the build (telegram-ios-master).
- iOS input bar: paperclip, rounded field "Message" with a sticker icon inside, mic. The current input panel style (glass) may differ.
- iOS profile: lowercase action buttons "call / mute / search / more" in translucent tiles; "Edit" capsule; back chevron in a circle. The current profile layout (button set, sizes, gift/"Message" buttons, tabs "Posts/Media/…") may differ. Unknown.
- iOS context menu style (row separators, icon set) may differ in the current build.
- iOS theme sheet: "Cancel / Select Theme / moon" header; curved 3D carousel. Current: unknown, verify.
- iOS preview: "Apply For This Chat" wording (title case "For") is probably old. Current iOS strings may be "Apply for Me" / "Apply for Me and Alicia". Verify in the language pack. The page-sheet presentation with black status bar may differ.
- Android: blue (#517DA2-like) action bar with white text = classic "Blue" theme; status bar icons hidden. Current Android default theme/header style: verify (tmessages-beta-private).
- Android popup menu: white card with icons. Current menu style (blur/rounded) may differ.
- Android input bar: sticker icon at left, paperclip + mic at right. Verify.
- Bubble shapes with tails; timestamps inside bubbles. Probably similar, verify.
- Service message for the wallpaper (rounded translucent box with circle thumbnail): verify current look.
- Lock-unlock particle effect and link "bold sweep": unknown if in-app (likely post-production); does not exist in the current app as far as is known.

## 9. Demo-mode requirements

Seed offline:
- Account: Telegram Premium ACTIVE for the final apply, but the "Apply for Me and Alicia" button must first show a lock that unlocks (needs a scripted state switch or a custom animation in demo mode).
- Contact "Alicia": avatar photo, Premium (star badge), username @moon, phone +888 0123 4568, bio "25 y.o. photographer from Rome", profile colour purple + 💜 background-emoji pattern (iOS profile). Presence: "last seen just now" (iOS start) / "online".
- Chat history: incoming photo (Paris sunset) with caption "Just landed in Paris 🇫🇷"; outgoing "What's first, The Louvre?" (read ✓✓); incoming "Probably croissants 😋"; outgoing LOL sticker (sticker file + set cached). All times 9:41 (iOS) / 10:09 (Android).
- Chat theme/wallpaper: the 🏠 default green pattern theme applied at start; the server chat-themes list (🌷 👨‍🏫 🏠 💜 💎 🎄 ⛄ 🐥 …) cached with their wallpapers/patterns.
- Device photo library: the Eiffel photo + 8–14 other photos in the exact grid order.
- Server-config gates: wallpaper "for both" Premium feature enabled; animated emoji ❤️‍🔥 + its interaction/full-screen effect cached.
- Offline functionality: theme preview switching; gallery picker; wallpaper preview with dark toggle and dimming; "upload" with a simulated progress 0→100 % (no network); service message insertion "You set a new wallpaper for Alicia and you."; incoming ❤️‍🔥 message insertion with effect playback at a scripted time; restoring the initial state for the loop.
- Scripted interactions (frame = source timing; scale to the remake): see §3. Taps: title (iOS 40–59), more (80–100), Change Wallpaper (130–154); ⋮ (Android 18–40), Set Wallpaper (72–92). Programmatic carousel scroll (iOS 185–299 / Android 124–238); tap on the link (iOS 278–299 / Android 220–239); tap on the photo (iOS 320–339 / Android 260–279); tap on the moon (iOS 380–399 / Android 318–339); slider drag out and back (iOS 438–535 left / Android 378–470 right); unlock animation (iOS 544–630 / Android 488–555); tap Apply for Me and Alicia (iOS 638–659 / Android 578–599); progress (iOS 681–716 / Android 621–656); incoming ❤️‍🔥 (iOS 740 / Android 690); return to start (iOS 910–929 / Android 840–869). Tap rings must be rendered.

## 10. Localization

UI strings (language pack): Back, last seen just now, online, Message, Edit, call, mute, search, more, username, phone, bio, Posts, Media, Files, Voice, Links, GIFs, Change Wallpaper, Start Secret Chat, Share Contact, Enable Auto-Delete, Clear Messages, Mute, Video Call, Search, Set Wallpaper, Clear History, Delete chat, Cancel, Select Theme / Select theme, Choose Wallpaper from Photos / Choose Wallpaper from Gallery, Choose Background / Choose background, Set a Color as Background / Set a Color as Wallpaper, Wallpaper, "{name} will be able to apply this wallpaper", preview sample texts ("Apply the wallpaper in this chat(.)", "Enjoy the view." / "Woo-hoo! Thanks"; these are app strings), Blurred, Motion, Apply For This Chat / Apply for Me, "Apply for Me and {name}", Dimming, Setting new wallpaper..., "You set a new wallpaper for {name} and you.", the percent format.

Content strings (per language): "Alicia" (name; also substituted into 3 UI strings), "Just landed in Paris 🇫🇷", "What's first, The Louvre?", "Probably croissants 😋", "@moon" (likely keep), "+888 0123 4568" (keep), "25 y.o. photographer from Rome", times 9:41 / 10:09 (locale time format, e.g. 24h).

Timing-sensitive lengths: "Apply for Me and {name}" (button width, unlock label shift); "{name} will be able to apply this wallpaper" (pill may wrap); "You set a new wallpaper for {name} and you." (wraps to 2 lines, may become 3); "Choose Wallpaper from Photos/Gallery" (bold sweep duration); menu item widths; "Setting new wallpaper..."; message bubble widths (affect the scroll offsets and where ❤️‍🔥 lands). The tap ring positions must follow the localized element positions.

## 11. Verification

Independent check of this storyboard against the extracted frames (contact sheets, native f_NNNNN frames, first/last.png, motion.csv, seam.txt) and ffprobe of both originals.

What was checked:
- ffprobe: iOS 720×1070, 60/1 fps, 15.500 s, 930 frames; Android 720×1074, 60/1 fps, 14.500 s, 870 frames. Matches §2.
- seam.txt: Android 1.9952, iOS 3.65326. Matches §2/§6.
- Region, status bar, theme: both clips show the top of the screen. iOS has a 9:41 status bar (cellular, Wi-Fi, battery), which turns black with white glyphs during the preview sheet. The Android top band (~45 px) is empty and blue. Both are light theme, with a dark preview in the middle. Confirmed.
- Motion onsets (value >0.3 after ≥10 quiet frames; frame = csv row index, since row 1 = frame 1 vs 0):
  - iOS 94, 143, 186, 380, 393, 439, 579, 639. 186, 380, 439 and 639 match row starts (±1). 579 is the particle-dissolve sub-beat of row 22 (~574). 94, 143 and 393 are the ring shrink/release phases inside tap rows 4, 7 and 17. They were not called out before and are now noted in those rows.
  - Android 337, 379, 519, 579 → rows 16 (340), 18 (378), the particle sub-beat of row 20 (~518) and row 22 (578). All explained.
  - The large transitions (iOS 61, 101, 156, 300, 340, 401, 660, 741, 911; Android 40, 93, 240, 280, 341, 600, 690, 841) sit on continuous sticker motion, so they do not trigger the onset rule. They line up with their rows.
  - Every row has motion in motion.csv. The "hold" rows are not fully static because the LOL sticker keeps animating.
- Strings: compared verbatim on iOS frames 0, 72, 120, 168, 312, 360, 420, 720, 768 and Android frames 0, 48, 108, 252, 300, 360, 660, 672. All entries in the §4 string table match, including case and punctuation: "Apply the wallpaper in this chat." (iOS, with period) vs "Apply the wallpaper in this chat" (Android); "Apply For This Chat" vs "Apply for Me"; "Select Theme"/"Select theme"; "Choose Background"/"Choose background"; "Set a Color as Background"/"Set a Color as Wallpaper"; "Dimming 30%"; "100 %"; times 9:41/10:09. No string errors were found.
- iOS vs Android differences in §7: spot-checked and all confirmed (entry point, subtitle, times, sheet titles, preview texts and buttons, slider type and direction, Android has no Cancel/search on "Choose background", the Android action-bar colour changes per theme).

What was wrong or missing, and what was corrected:
1. Tap-ring end frames were too early. Each ring keeps fading for ~6–15 frames into the next transition (e.g. the iOS Apply ring is visible until ~676 over the sheet dismissal; the Android Apply ring until ~612; the Android ⋮ ring until ~54; the Android Set Wallpaper ring until ~98). Added to the tap-indicator note and to the iOS rows 4/7/17/24 and Android rows 2/5/22.
2. Unexplained motion onsets iOS 94/143/393 (ring shrink/release) are now described in their rows.
3. iOS theme carousel: the preview does not simply follow the centred cell. A pink-lilac preview shows while 🐥 and then 🏠 are centred (~246–270), and the green 🏠 returns only at ~276. Corrected in iOS row 10.
4. Android theme carousel: at ~156 the centred cell is 🎄 (orange-yellow wallpaper, green bar), not 💎. 💎 passes at ~150. The pink-lilac/mauve preview lag (~192–204) is the same as on iOS. Corrected in Android row 8.
5. Assets that were missing: the QR-code icon in the iOS profile username row, and the theme-cell emoji (the selected cell shows a larger animated emoji). Added to §5.

Not changed (verified correct): all frame counts, sizes, seams, loop analysis, the string table, the unlock-animation sub-timings (iOS shackle ~552, glow ~564, particles ~576–600, bold ~600–624; Android shackle ~492, glow ~504, particles ~516–540), the progress timings, the ❤️‍🔥 timings, and the rewind timings (iOS 911–929, Android 841–869).


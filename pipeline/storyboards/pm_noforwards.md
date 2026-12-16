# pm_noforwards — "Disable Sharing" in private chats (storyboard)

Sources: `premium_promo_videos/ios/pm_noforwards.mp4`, `premium_promo_videos/android/pm_noforwards.mp4`.
All frame numbers are SOURCE frame indices at 60 fps (frame N = N/60 s). Pixel coordinates refer to the 720×1070 source.

## 1. Summary

The clip shows the Premium feature **Disable Sharing** (no-forwards / content protection in one-to-one chats). In a chat with the contact "Penelope" (album of 5 cat photos, an outgoing animated dino sticker, an incoming call), the user taps the chat title, opens Penelope's profile, opens the overflow menu ("more" / ⋮), and taps **Disable Sharing**. A sheet with a raised-hand emoji explains the three effects (No Screenshots / No Forwarding / No Saving). The user confirms with **Disable Sharing**. Back in the chat, the service message "You disabled sharing in this chat" appears. The user long-presses the photo album. The context menu first shows Copy / Forward / Share / Save Image (Android: Save to Gallery). A red rounded box outlines those four items, flashes red, and they disintegrate into dust. Only Reply / Pin / Delete remain, with the footer "You disabled copying and forwarding in this chat." The menu closes. A screenshot is then taken (white flash). The screenshot shrinks into a framed phone mock that shows the chat **without any messages**, under the label "Screenshot Blocked". The mock zooms back to full screen, back to the starting chat. The viewer should notice three results: forwarding/copying/saving actions are removed, screenshots of the chat come out empty, and all of it is enabled from the profile in two taps.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 13.000 s |
| frame count | 780 (0–779) |
| fps | 60 |
| region | TOP of the phone screen (status bar → nav bar → content). The composer is at the bottom edge of the crop. In the screenshot mock (frames ~640–760) a keyboard with a predictive bar ("The" / the / to) sits directly under the composer, so the source was very likely recorded with the keyboard open and cropped just below the composer (not provable from the main frames). Measured: 720 px width ⇒ if 402 pt wide, the crop shows the top ≈597 pt. The composer's bottom edge is at ≈1055 px ≈ 589 pt. |
| status bar | visible throughout (it stays on top even over the sheet and the "Screenshot Blocked" scene). It shows "9:41", 4-bar cellular, Wi-Fi, full battery. Glyphs are dark on the chat and white on the profile header, the dimmed sheet background and the purple screenshot scene. The mock phone also has its own small status bar "9:41". |
| theme | light (day). Pink→peach→lavender gradient pattern wallpaper. |
| seam (first vs last) | 3.894 (my 160 px grey check: 2.18) |
| loop clean | NO (>0.5). The last frame is still in the final zoom-in settle (slightly soft and scaled). The motion is still ≈0.7–1.0 per frame at 776–778 and continues at frames 0–2 (0.36–0.56). |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 13.000 s |
| frame count | 780 (0–779) |
| fps | 60 |
| region | TOP of the screen. The app header starts at y=0 and the composer is at the bottom edge. The mock (frames ~640–760) shows a QWERTY keyboard directly under the composer, so the keyboard was likely open and cropped. |
| status bar | NOT visible. The top ≈50 px of the header is an empty translucent area with no time or icons. The mock phone also has no status bar. |
| theme | light (day), same gradient pattern wallpaper as iOS |
| seam | 3.410 (my 160 px grey check: 1.86) |
| loop clean | NO, same cause as iOS (the final zoom has not settled at frame 779) |

## 3. Timeline

Tap indicator style (both platforms): a translucent white/lavender ring (≈180–220 px outer diameter, thick stroke). It appears expanded on touch-down, then contracts and fades on release. The ring is a post-production overlay, not app UI.

### iOS
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 2 | 3 | Tail of the loop-closing zoom (chat, start state). | no | whole frame settling slightly; emoji-status sparkles |
| 2 | 3 | 0.05 | 28 | 26 | Tap on the title pill "Penelope / last seen just now". | yes — ring centred on title pill (~360,150); grows 3–9, contracts/fades 15–28 | ring |
| 3 | 29 | 0.48 | 57 | 29 | Chat → profile. The title pill morphs into a glass card that grows to full screen (blurred), then resolves into Penelope's profile (purple header with pig pattern, avatar, name, buttons). Strong motion 29–47, settling 48–57. | no | title pill/card, whole screen blur→sharp, avatar scale |
| 4 | 58 | 0.97 | 61 | 4 | Profile static. | no | — |
| 5 | 62 | 1.03 | 87 | 26 | Tap on the "more" button (4th action button). | yes — ring on "••• more" (~612,500); grows 62–72, contracts 75–87 | ring |
| 6 | 88 | 1.47 | 130 | 43 | The overflow menu opens out of the "more" button as a blurred glass blob (90–100). It becomes a glass context menu with 8 items over the profile (102–112), and the labels settle and sharpen (112–130). | no | menu (scale/position from the "more" button), item labels |
| 7 | 131 | 2.18 | 149 | 19 | Menu static. | no | — |
| 8 | 150 | 2.50 | 176 | 27 | Tap on "Disable Sharing". The row gets a grey highlight at ~176–178. | yes — ring on "Disable Sharing" row (~485,760); grows 150–160, contracts 163–176 | ring, row highlight |
| 9 | 177 | 2.95 | 210 | 34 | The menu morphs into the "Disable Sharing" sheet. A blurred card expands to full width (177–190) and the sheet resolves (190–200). The background profile dims and darkens. The ✋ emoji grows from ~60 % to full size (196–210). | no | menu→sheet card, background dim, hand emoji |
| 10 | 211 | 3.52 | 268 | 58 | Sheet static (hand emoji at rest). | no | — |
| 11 | 269 | 4.48 | 295 | 27 | Tap on the blue "Disable Sharing" button. | yes — ring on the button centre-bottom (~360,1000); grows 269–275, contracts 282–291 | ring |
| 12 | 296 | 4.93 | 312 | 17 | The sheet collapses downward into a small rounded card at the bottom (hand still visible, ~300) and slides out. The chat behind fades in from blur. | no | sheet, chat blur |
| 13 | 312 | 5.20 | 330 | 19 | Service message "You disabled sharing in this chat" pops in (scales from small, 314→328) above the composer. All messages shift up by the pill height (~35 px). | no | service pill, message list |
| 14 | 331 | 5.52 | 362 | 32 | Settle. The gradient wallpaper animates (Telegram's gradient shift on a new message); motion 0.4–1.9. | no | wallpaper gradient |
| 15 | 363 | 6.05 | 414 | 52 | Long-press on the album (middle photo, tabby on blue). The ring stays and slowly contracts. At 374 the dino sticker starts its animation: it turns away and its frame changes pink→purple→blue (it plays until ~612). | yes — ring held on middle album photo (~300,330), 363–414 | ring, sticker, wallpaper |
| 16 | 415 | 6.92 | 445 | 31 | Context menu opens. The chat blurs and the nav bar disappears. The album is lifted and scrolled down so the whole 5-photo album is visible (top 2 photos now on screen). A glass menu morphs in under it (scrambled labels 420–430, settled ~440): Reply, Copy, Forward, Share, Save Image, Pin, Delete. The footer is below the crop. | no | album position, blur, menu morph |
| 17 | 446 | 7.43 | 456 | 11 | A red rounded-rect stroke draws around Copy…Save Image (from the top centre around both sides), with a faint red tint. | no | red outline (post-production) |
| 18 | 457 | 7.62 | 494 | 38 | Hold with the red outline. Small background motion from the blurred sticker. | no | blurred background sticker |
| 19 | 495 | 8.25 | 502 | 8 | The outline becomes a solid red fill (~494–498), then the red vanishes (~500–502). | no | red fill |
| 20 | 503 | 8.38 | 519 | 17 | Copy/Forward/Share/Save Image disintegrate into grey dust particles. The menu shrinks to Reply/Pin/Delete. The footer "You disabled copying and forwarding in this chat." comes up into view. Album and menu move down about 90 px (the album returns towards its original place). | no | 4 items (dust), menu height, album+menu y |
| 21 | 520 | 8.67 | 591 | 72 | Particles drift right/up and fade by ~585. Then static. | no | dust particles |
| 22 | 592 | 9.87 | 629 | 38 | The menu closes: menu and blur fade out, the album drops back into the bubble, and the nav bar and composer return (592–610). The sticker finishes its animation back to its first pose (~606–612). Settle until 629 (frame 629 is the last chat frame, service message visible, sticker in first pose). No tap indicator is shown for the dismiss. | NO (no ring visible) | menu, blur, album, sticker |
| 23 | 630 | 10.50 | 630 | 1 | Hard cut to a white flash (screenshot). Motion value 92.5 (629→630). The white is already a rounded card slightly inset over the dark purple background (purple shows in the corners), i.e. the screenshot card is white at full size, not a full-frame flash. | no | full frame |
| 24 | 631 | 10.52 | 668 | 38 | The flash fades (631–636). The "screenshot" is an image of the chat with ALL messages missing (only wallpaper, nav bar, composer and keyboard). It shrinks into a phone-outline mock with corner brackets on a dark purple background (636–650). The label "[crossed camera] Screenshot Blocked" decodes from pixel-noise blocks (642–668). | no | screenshot card scale, label glitch reveal |
| 25 | 669 | 11.15 | 748 | 80 | Static hold of "Screenshot Blocked" + mock. | no | — |
| 26 | 749 | 12.48 | 779 | 31 | The mock zooms back to full screen. Its content crossfades from the empty chat to the start-state chat (album, sticker, call, NO service message, no keyboard). The label fades out (750–754). Still settling at 779. | no | mock scale, content crossfade, label |

### Android
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 1 | 2 | Tail of the loop-closing zoom. | no | slight settle |
| 2 | 2 | 0.03 | 28 | 27 | Tap on the header name/avatar area. | yes — lavender ring centred ~(270,110) over avatar+name "Penelope"; grows 2–9, contracts 15–28 | ring |
| 3 | 29 | 0.48 | 57 | 29 | Chat → profile. The chat dims and shifts. The profile slides in from the right (34–44), its purple header expands and unblurs, and it settles by ~57. | no | chat, profile page x-position, header blur |
| 4 | 58 | 0.97 | 61 | 4 | Profile static. | no | — |
| 5 | 62 | 1.03 | 88 | 27 | Tap on the ⋮ overflow icon (top-right). | yes — ring on ⋮ (~650,95); grows 62–70, contracts 75–88 | ring |
| 6 | 89 | 1.48 | 117 | 29 | The overflow menu opens as a blurred rounded blob expanding from the ⋮ (90–100), resolving into a white popup with 8 items (102–117). The animation is iOS-like, not stock Android. | no | menu morph |
| 7 | 118 | 1.97 | 149 | 32 | Menu static. | no | — |
| 8 | 150 | 2.50 | 176 | 27 | Tap on "Disable Sharing" (row highlight ~176–178). | yes — ring on "Disable Sharing" row (~480,545); grows 150–160, contracts 163–176 | ring, row highlight |
| 9 | 177 | 2.95 | 210 | 34 | The menu morphs into the "Disable Sharing" bottom sheet (same choreography as iOS). The background dims to grey. The ✋ grows ~196–210. | no | menu→sheet, dim, hand |
| 10 | 211 | 3.52 | 268 | 58 | Sheet static. | no | — |
| 11 | 269 | 4.48 | 295 | 27 | Tap on the "Disable Sharing" button. | yes — ring on button centre-bottom (~360,1000) | ring |
| 12 | 296 | 4.93 | 312 | 17 | The sheet collapses into a small card at the bottom and slides out. The chat unblurs. | no | sheet, blur |
| 13 | 313 | 5.22 | 330 | 18 | The service message "You disabled sharing in this chat" pops in. The messages shift up. | no | service pill, list |
| 14 | 331 | 5.52 | 373 | 43 | Settle (wallpaper gradient animation, 0.4–2.2). | no | wallpaper |
| 15 | 374 | 6.23 | 391 | 18 | The sticker starts its animation (turns away; frame pink→purple→blue, plays until ~612). | no | sticker |
| 16 | 392 | 6.53 | 413 | 22 | Long-press at the album's right edge. | yes — ring held at ~(600,300), right edge of the 3rd photo / wallpaper; 392–413 | ring, sticker |
| 17 | 414 | 6.90 | 434 | 21 | Context popup opens over the album. It expands from the top (Reply, Copy, Forward first, then full). The chat dims (no blur, no lift) and the header stays. Items: Reply, Copy, Forward, Share, Save to Gallery, Pin, Delete, then a grey divider and the footer "You disabled copying and forwarding in this chat." (visible from the start). | no | popup scale, dim |
| 18 | 435 | 7.25 | 446 | 12 | Popup static. | no | sticker (dimmed) |
| 19 | 447 | 7.45 | 456 | 10 | A red outline draws around Copy…Save to Gallery with a red fill flash (448–452); the fill fades to a light pink tint (~456). | no | red outline/fill |
| 20 | 457 | 7.62 | 494 | 38 | Hold with outline and pink tint. | no | sticker |
| 21 | 495 | 8.25 | 502 | 8 | Red fill flash again, then the red disappears (~502). | no | red fill |
| 22 | 503 | 8.38 | 519 | 17 | The four items disintegrate into dust. The popup shrinks to Reply/Pin/Delete + footer and jumps down from top y≈85 to y≈185 (anchored under the album's middle). | no | items, popup height and y |
| 23 | 520 | 8.67 | 591 | 72 | Particles drift and fade (~585), then static. | no | particles |
| 24 | 592 | 9.87 | 629 | 38 | The popup fades out (592–609) and the dim clears. The sticker returns to its first pose (~612). Settle. No tap indicator. | NO | popup alpha, dim, sticker |
| 25 | 630 | 10.50 | 630 | 1 | Hard cut to a white flash (81.4, 629→630); white rounded card slightly inset over purple, as on iOS. | no | full frame |
| 26 | 631 | 10.52 | 668 | 38 | The flash fades. The empty-chat screenshot (header, wallpaper, composer, QWERTY keyboard) shrinks into the framed mock. The "Screenshot Blocked" label decodes from pixel noise (642–668). | no | mock, label |
| 27 | 669 | 11.15 | 748 | 80 | Static hold. | no | — |
| 28 | 749 | 12.48 | 779 | 31 | Zoom back to full screen with a crossfade to the start-state chat. | no | mock scale, crossfade |

## 4. Screens & UI

Screens in order: (A) chat with Penelope → (B) Penelope's profile → (C) profile overflow menu → (D) "Disable Sharing" sheet → (A') chat with service message → (E) message context menu (before/after removal) → (A') chat → (F) "Screenshot Blocked" scene with a phone mock of the empty chat → (A).

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (system) | status bar (and the mock's status bar) | iOS |
| Penelope | content | chat nav title pill (iOS) / header title (Android); profile name; mock header | both |
| last seen just now | ui | under the name in chat header, profile, mock | both |
| 9:41 PM | ui (time format) | album timestamp badge (bottom-right of album) | both |
| Incoming call | ui | call service bubble (incoming, left) | both |
| 9:41 PM (1 minute) | ui (time + duration format) | call bubble subtitle, with green ↙ arrow | both |
| Message | ui | composer placeholder | both |
| Edit | ui | profile top-right glass button | iOS |
| call / mute / search / more | ui | profile action buttons (lowercase) | iOS |
| Message / Mute / Call / Video | ui | profile action buttons | Android |
| Dance of the Knights | content | profile music row (track title, bold) | both |
| Symphony Orchestra | content | profile music row (artist, after " - "), then ">" chevron | both |
| date of birth | ui | profile info card label (above value) | iOS |
| Date of birth | ui | profile info card label (below value) | Android |
| 4 Jan | content (date, locale-formatted) | birthday value | both |
| bio | ui | info card label (above value) | iOS |
| Bio | ui | info card label (below value) | Android |
| Always chasing sunsets and new places. | content | bio value | both |
| Posts | ui | profile tab (selected) | both |
| Gifts | ui | profile tab + 3 gift icons | both |
| Media / Files / Voice (cut as "Voic") | ui | profile tabs | iOS |
| Archived Posts | ui | profile tab | Android |
| Start Secret Chat | ui | overflow menu item 1 (iOS) / 4 (Android) | both |
| Share Contact | ui | overflow menu item 2 | iOS |
| Send a Gift | ui | overflow menu item 3 (iOS) / 2 (Android) | both |
| Translate | ui | overflow menu item 4, then a separator | iOS |
| Enable Auto-Delete | ui | overflow menu item 5 | iOS |
| Auto-Delete | ui | overflow menu item 1, followed by a thick gap divider | Android |
| Edit Contact | ui | overflow menu item 3 | Android |
| Add to Home Screen | ui | overflow menu item 5 | Android |
| Disable Sharing | ui | overflow menu item (iOS 6th, Android 6th); sheet title; sheet button | both |
| Clear Messages | ui | overflow menu item 7 | iOS |
| Delete Contact | ui | overflow menu item 7 | Android |
| Block User | ui (destructive, red) | overflow menu last item | both |
| No Screenshots | ui | sheet row 1 title | both |
| Disable screenshots and screen recordings in this chat. | ui | sheet row 1 text | both |
| No Forwarding | ui | sheet row 2 title | both |
| Disable message forwarding to other chats. | ui | sheet row 2 text | both |
| No Saving | ui | sheet row 3 title | both |
| Disable copying text and saving photos and videos to Photos. | ui | sheet row 3 text | iOS |
| Disable copying texts and saving photos and videos to gallery. | ui | sheet row 3 text | Android |
| You disabled sharing in this chat | ui (service message) | centred pill above composer | both |
| Reply / Copy / Forward / Share / Pin / Delete | ui | message context menu (Delete is red on iOS, black/default on Android) | both |
| Save Image | ui | context menu item 5 | iOS |
| Save to Gallery | ui | context menu item 5 | Android |
| You disabled copying and forwarding in this chat. | ui | context menu footer | both |
| Screenshot Blocked | overlay (post-production) | label at top of screenshot scene, with crossed-camera icon | both |
| "The" / the / to | ui (system keyboard) | iOS keyboard predictive bar in the mock | iOS |
| Q W E R T Y U I O P (iOS lowercase q w e r t y u i o p) | ui (system keyboard) | keyboard top row in the mock | both |

UI elements per screen:
- (A) iOS: glass back "<" circle (left), glass title pill (name + emoji status + "last seen just now"), contact avatar circle (right). Message list: incoming 5-photo album (2+3 grid, the top row is mostly under the nav bar), outgoing sticker (right), incoming "Incoming call" bubble with a purple phone glyph. Floating composer: glass paperclip circle, "Message" field with a sticker icon (circle/moon glyph) at its right end, glass mic circle. Android: opaque blurred white header with ← arrow, avatar, name + emoji status, "last seen just now", ⋮. Composer: rounded field with smiley, "Message", paperclip and a filled purple mic circle.
- (B) Profile: purple header with a pig-emoji pattern radiating around the avatar, large avatar, name + emoji status, status, 4 action buttons, music row, white info card, tab bar, posts grid (3 visible thumbnails).
- (C) Overflow menu: iOS glass menu with icons, separator after Translate; Android white popup with icons and a thick divider after Auto-Delete.
- (D) Sheet: iOS has a grabber, a glass "X" close circle (top-left), large ✋, bold title, 3 rows with blue outline icons (crossed camera, crossed forward arrow, crossed download) and a full-width blue pill button. Android: no grabber, no close button, black outline icons, blue (lighter) pill button.
- (E) Context menu: iOS glass menu under a lifted album with a blurred background. Android white popup over the album with a dimmed background.
- (F) Dark purple gradient background, crossed-camera icon + "Screenshot Blocked" (white), phone mock (rounded screen, white corner brackets and side ticks), mock content = empty chat + keyboard.

## 5. Assets

| type | description | animated? | where | platform | origin |
|---|---|---|---|---|---|
| avatar | Penelope: young woman holding two orange halves over her eyes, tongue out, hair in two buns, red sweater, orange background | no (photo) | chat header, profile, mock | both | custom content |
| custom_emoji | Emoji status: gold ring with a panther/leopard head (black spots) and white sparkles around it | probably (the sparkles twinkle); cannot be confirmed from the frames | next to the name in chat header, profile, mock | both | custom/collectible emoji (from a Telegram set; exact set unknown) |
| photo ×5 | Album: (1) ginger cat stretching on a light floor, (2) grey-white kitten on a bed/pillows, (3) fluffy white/calico cat with a butterfly on its nose on a teal background, (4) tabby cat looking up on a solid blue background, (5) ginger Maine-Coon-like cat lying on a wooden table | no | incoming album | both | custom content |
| sticker | Green cube-headed dino with big eyes, hands clasped, yellow belly, inside a pink rounded-square frame with yellow sparkles. Animation: it turns away/sideways, the frame changes pink→purple→blue, then it comes back to the first pose | yes (plays ~374–612) | outgoing sticker | both | Telegram sticker set (identity unknown; custom content choice) |
| wallpaper | Gradient (pink/magenta left, peach top-right, lavender bottom) with a doodle pattern: hearts, "LOVE", bunny, cat face, rainbow, envelope, gift box, phone with hearts, teddy bear, swans, cake, etc. | gradient animates on the new service message | chat background | both | Telegram built-in pattern wallpaper (exact pattern/colours to be matched) |
| profile background | Purple profile colour/backdrop with a pig-face emoji pattern around the avatar | no | profile header | both | Telegram profile colour + background emoji (pig) — premium profile customisation; exact pattern emoji unknown |
| gift icons ×3 | iOS: blue ring box with a gold ring, teddy bear with a red bow, rainbow/striped toy. Android: plum, purple perfume bottle, rose under a glass dome | likely static thumbnails | "Gifts" tab | iOS / Android (different sets!) | Telegram gifts (content) |
| photo ×3 (posts) | iOS: castle/manor under a blue sky, orange sunset, lavender field. Android: tall gate-shaped skyscraper at dusk, starry night sky, colourful impasto paint texture | no | profile posts grid (partially visible) | iOS / Android (different) | custom content (stories) |
| animated_emoji | ✋ raised hand (Apple-style art) that scales/pops in | yes (intro ~196–210) | sheet header | both | Telegram bundled animated emoji for the sheet |
| icon | Menu icons (lock, share arrow, gift, translate, timer, crossed forward, clear bubble, hand stop; Android: timer, gift, pencil, lock, home+, crossed forward, trash, hand). Sheet icons, context menu icons, composer icons, crossed-camera icon | no | menus/sheet | both | app bundled (the crossed camera in the label is a post-production overlay) |
| other | Tap ring overlay, red outline/fill highlight, dust particle effect, white flash, phone-mock frame with brackets, glitch text reveal | yes | overlays | both | post-production (After Effects); not in the app |
| other | music track "Dance of the Knights — Symphony Orchestra" (profile music) | no | profile music row | both | custom content (an audio file must exist for the profile music) |

## 6. Loop

- Seam: iOS 3.894, Android 3.410, so the loop is not perfect (target ≤0.5). The layout of frame 779 is identical to frame 0 (start-state chat, no service message). The difference comes from the final zoom/crossfade not having settled: frame 779 is slightly scaled and soft, and motion is still 0.7–1.0 per frame at 776–778 and 0.36–0.56 at 0–2. My grey check gives 0↔779 = 2.18 (iOS) / 1.86 (Android) versus 776↔0 = 4.8/3.9, so the image is converging but the clip is cut before it lands.
- What changes in the scenario: sharing gets disabled (service message added, content protection on). The original "resets" by cheating: the screenshot mock zooms back into the pre-change chat.
- For the remake: the end state must equal frame 0. That means the same chat scroll position, no service message, sticker at its first frame, emoji status at the same phase, keyboard state equal, the same status bar. Options:
  1. Keep the original device. After the "Screenshot Blocked" hold, zoom back and crossfade into a capture of the start state. Make the zoom finish ≥10 frames before the end, then hold the exact start frame (static), so first = last.
  2. In-app: after the screenshot scene, re-enable sharing off-camera (demo mode deletes the service message and restores noforwards = false) so the real app returns to the start state. Then zoom into the live chat.
  Either way, the sticker must not be playing at frames 0 and 779, and the wallpaper gradient must be at its initial phase. The custom-emoji status animation should be paused or loop-aligned.

## 7. iOS vs Android

- Status bar: iOS shows a 9:41 status bar; Android shows none (an empty band above the header).
- Navigation: iOS morphs the title pill into the profile. Android slides the profile in from the right.
- Profile: buttons call/mute/search/more (iOS) vs Message/Mute/Call/Video (Android). The overflow is opened via the "more" button (iOS) vs the ⋮ in the header (Android). iOS has an "Edit" button. Info labels sit above the values on iOS and below them on Android. Tabs are Posts/Gifts/Media/Files/Voice (iOS) vs Posts/Gifts/Archived Posts (Android). The gift icons and post thumbnails differ.
- Overflow menu: the items and their order differ. iOS: Start Secret Chat, Share Contact, Send a Gift, Translate | Enable Auto-Delete, Disable Sharing, Clear Messages, Block User. Android: Auto-Delete | Send a Gift, Edit Contact, Start Secret Chat, Add to Home Screen, Disable Sharing, Delete Contact, Block User.
- Sheet: iOS has a grabber, an X close button, blue icons and "…to Photos.". Android has none of those, uses black icons and the wording "Disable copying texts … to gallery.".
- Context menu: iOS lifts the album above a blurred chat with the footer initially out of view; its item is "Save Image". Android shows a popup over the album with a dimmed chat and the footer visible from the start; its item is "Save to Gallery", and its "Delete" item is black (iOS: red). After the removal the Android popup jumps down ~100 px.
- Long-press: iOS 363–414 (52 f) on the middle photo. Android 392–413 (22 f) at the album's right edge. The sticker starts at 374 on both.
- Menu settle: iOS ~130, Android ~117. All other beat frames are identical (same AE template): taps at 3/2, 62, 150, 269; flash at 630; zoom at 749 (first changed frame 750). Both clips are 780 frames.
- Keyboard in the mock: iOS lowercase keys with a predictive bar ("The", the, to). Android uppercase QWERTY with no suggestion bar visible.

## 8. Old-design elements

- iOS: the frames already look like the iOS 26 "glass" design (glass back circle, title pill, floating composer, glass menus, glass X in the sheet). Whether the current telegram-ios-master matches pixel-for-pixel (pill size, menu blur tint, profile layout of the "more" button and "Edit", the info-card labels, the profile music row) is UNKNOWN. It must be compared in the simulator.
- Possibly outdated on iOS: the overflow menu contents/order (the current build may differ, e.g. "Share Contact", "Translate"), the "Enable Auto-Delete" wording, the sheet layout (grabber + X), and the "Save Image" item wording.
- Android: solid white blurred header without a status bar, white popup menus with thick gap dividers, a sheet without a grabber, and profile buttons in filled purple tiles. Whether tmessages-beta-private has a redesigned header/menus/composer is UNKNOWN and must be checked in the beta build. The menu→sheet morph and the sheet-collapse animation seen on Android are iOS-style post-production and are probably not native Android behaviour.
- The red outline/fill, the dust dissolve of menu items, the screenshot flash + "Screenshot Blocked" mock with glitch text, and the tap rings are post-production. In the real app, with sharing disabled, Copy/Forward/Share/Save simply aren't in the menu. Both apps do have a dust/disintegration effect for message deletion, which might be reusable; this is unconfirmed.

## 9. Demo-mode requirements

Seed offline:
- Own account: Premium (Disable Sharing in private chats is Premium-gated). Clock 9:41 / message times 9:41 PM. iOS status bar 9:41, full signal/Wi-Fi/battery. Android status bar hidden or empty as in the original (or a standard one per the new brief).
- Contact "Penelope": avatar photo, emoji status (gold panther ring custom emoji), presence "last seen just now", profile colour purple + pig background emoji pattern, profile music "Dance of the Knights" by "Symphony Orchestra", birthday 4 Jan, bio "Always chasing sunsets and new places.", 3 received gifts (per platform), posts/stories with ≥3 photos.
- Chat: incoming album of 5 photos (9:41 PM), outgoing animated sticker (dino set), incoming call service message (9:41 PM, 1 minute). Pattern gradient wallpaper. Initial noforwards = false.
- Server-config gates: Premium state, the noforwards feature for private chats, gifts/profile-music/stories tabs, profile background emoji, all without network.
Functionality that must work offline:
- The profile overflow menu, the Disable Sharing sheet, toggling noforwards locally, and inserting the service message "You disabled sharing in this chat".
- The context menu honouring noforwards (items removed + footer).
- Wallpaper gradient animation and sticker playback.
- Content-protected screenshot rendering (a capture showing the chat without messages, or a scripted equivalent).
- Keyboard open (composer above the keyboard) if the original framing is to be reproduced.
Scripted interactions (60 fps timing, source frames):
- tap title (down 3, up 28) → profile
- tap more/⋮ (down 62, up 87) → menu
- tap Disable Sharing (down 150, up 176) → sheet
- tap the sheet button (down 269, up 295) → service message
- long-press the album (iOS 363–414, Android 392–413) → context menu shown with ALL items first (needed for the "removal" beat)
- at 503 remove the restricted items (dust)
- dismiss the menu at 592 without a visible tap
- screenshot beat at 630 (629 = last chat frame)
- return to the start state by 749–779
Post-production overlays: tap rings, red outline/flash, flash, mock frame, "Screenshot Blocked" label.

## 10. Localization

UI strings (from the language packs):
- last seen just now; Message; Incoming call; "(1 minute)"; the time format 9:41 PM
- Edit; call / mute / search / more (iOS); Message / Mute / Call / Video (Android)
- date of birth / Date of birth; bio / Bio
- Posts, Gifts, Media, Files, Voice, Archived Posts
- Start Secret Chat, Share Contact, Send a Gift, Translate, Enable Auto-Delete / Auto-Delete, Edit Contact, Add to Home Screen, Disable Sharing, Clear Messages, Delete Contact, Block User
- sheet: title, 3 row titles + 3 row texts, button
- You disabled sharing in this chat
- Reply, Copy, Forward, Share, Save Image / Save to Gallery, Pin, Delete
- You disabled copying and forwarding in this chat.
- "Screenshot Blocked": an overlay string; it may not exist in the language pack, so it needs a translation per language
- system keyboard layout and predictions (per locale keyboard)

Content strings (translate/adapt per language): Penelope; Always chasing sunsets and new places.; 4 Jan (date format per locale); Dance of the Knights; Symphony Orchestra.

Length/timing notes:
- Long localized menu items (e.g. "Disable Sharing", "Add to Home Screen") widen or wrap menus. The tap ring position on "Disable Sharing" must follow the row.
- The sheet row texts may wrap to 3 lines and push the button lower, so the button tap point moves.
- The service-message pill and the context-menu footer may wrap to 2–3 lines, changing the menu height and the dust area.
- "Screenshot Blocked" with its icon must fit within 402 pt.
- Hold durations (sheet 211–268, final hold 669–748) should stay fixed. Reading time is acceptable.

## 11. Verification

Independent check against frames, motion.csv, seam.txt and ffprobe of both originals.

Checked:
- ffprobe: both 720×1070, 60/1 fps, 13.000 s, 780 frames. Matches. Seam iOS 3.89401, Android 3.40974. Matches.
- Region (top), status bar (iOS 9:41 + signal/Wi-Fi/battery, Android blank band, no status bar, mock without one), light theme: confirmed on first.png/last.png and native frames.
- Motion onsets (value >0.3 after ≥10 quiet frames; csv row k = diff into frame k+1). iOS onsets: 153, 297, 481, 593, 750. Android: 77, 153, 297, 593, 750. All fall within ±2 frames of a timeline row (Disable Sharing tap, sheet collapse, small hold motion in iOS row 18, menu dismiss, final zoom; Android ⋮ ring contraction). No unexplained onsets. Continuous-motion beats checked too: profile transition starts at 30, menu morph at 90–91, sheet morph at 178, context menu at 416 (iOS) / 415 (Android), dust at 504, all within 1 frame of the rows. Row start frames are generally the last static frame (first changed frame = start+1). Static rows (4, 7, 10, 25 iOS; 4, 7, 10, 27 Android) are static in the csv.
- Strings: compared verbatim on native frames 0, 6, 12, 60, 66, 138, 156, 240, 276, 360, 384, 402, 480, 570, 629, 702 (both platforms). All names, times ("9:41 PM", "9:41 PM (1 minute)"), profile labels, overflow-menu items, sheet texts (iOS "…to Photos.", Android "copying texts … to gallery."), service message, context-menu items, footer and "Screenshot Blocked" match the table.
- Tap targets: iOS title pill, "more" (~612,504), Disable Sharing row (~504,768), sheet button (~360,985); Android header (~270,110), Disable Sharing row (~490,540), sheet button and album long-press (~640,265) are within the stated positions.
- Assets: avatar, gold panther-head bangle emoji status with sparkles, pig-face profile pattern, 5 cat photos, dino sticker (pink→purple/blue frame while animating), love-doodle gradient wallpaper, gift icons (iOS ring box/teddy/rainbow toy; Android plum/perfume/rose dome), post thumbnails (iOS castle/sunset/lavender; Android gate skyscraper/starry sky/paint), ✋ emoji, keyboards in the mocks. No omitted asset found.
- iOS vs Android claims spot-checked: status bar, profile buttons and label order, tabs, overflow-menu contents, sheet grabber/X, Save Image vs Save to Gallery, footer visibility, keyboard case. All confirmed.

Wrong and corrected:
1. Screenshot flash frame: the white frame is 630 (10.50 s), not 629. Frame 629 is still the chat (luma 153 iOS / 164 Android → 233/234 at 630). iOS rows 22–24 and Android rows 24–26 renumbered (fade 631–636); section 7 and section 9 updated. Also noted that the white flash is a rounded card slightly inset over the purple background, not a full-frame white.
2. Android context menu "Delete" is black/default, not red (red only on iOS). String table and section 7 updated.


# message_privacy — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/message_privacy.mp4`, `premium_promo_videos/android/message_privacy.mp4`.
All frame numbers are SOURCE frame indices at 60 fps (frame 0 = 0.000 s, frame 990 does not exist; last = 989).
Pixel coordinates below refer to the 720×1070 source frame (scale ≈ 1.79 px/pt, i.e. 402 pt ≈ 720 px).

## 1. Summary

The clip demonstrates **Message Privacy / paid messages**: on the *Privacy → Messages* screen the user can restrict who can message them
(“My Contacts and Premium Users”) or **Charge for Messages** with a Stars price slider. The clip shows both sides: the owner flips the
setting, and a 3D cube rotation shows how the chat looks to an outsider (“Alice”): first a lock card “Subscribe to Premium to message
Alice. / Get Premium”, then (after the owner picks Charge for Messages and drags the price from 750 down to 100 Stars) a lock card
“Alice charges ⭐100 for each message. / Buy Stars” with the input placeholder “Message for ⭐100”. The sender types a message, taps the
“⭐100” send button, confirms a **Confirm Payment** alert (balance pill “Your balance is ⭐9500/9000”), the message is sent, golden stars
fly from the message to Alice’s avatar, Alice replies with text + an animated sticker, a second message is sent with no alert
(“Don’t ask again” was checked) and a “Message sent! You paid 100 stars.” toast appears. The viewer should notice: (a) the
three privacy options, (b) that a price is set with a slider, (c) the outsider's locked chat, (d) paying Stars per message.
The clip ends by rotating back to the Messages screen in its initial state (Everybody selected).

## 2. Format

| property | iOS | Android |
|---|---|---|
| pixel size | 720 × 1070 | 720 × 1070 |
| duration | 16.500 s (container and picture: 990 frames × 1/60 s) | same |
| frame count | 990 (0…989) — ffprobe `-count_frames` nb_read_frames = 990 | 990 (0…989) |
| fps | 60 | 60 |
| region | TOP of the phone (status bar, nav bar, content); bottom of the screen is cropped — the chat input bar sits at y≈990–1070 because the screen content is shorter than a full phone (crop ends ~600 pt from top) | TOP of the phone (status-bar area, action bar, content) — same crop |
| corners | top-left/top-right corners of the frame are black, rounded (≈90 px radius) — phone-screen mask baked into the video | same |
| status bar | visible: “9:41” left, cellular 4 bars + Wi-Fi + full battery (black glyphs, light) on the right. NO Dynamic Island in normal frames; a black Dynamic Island pill appears only frames 586–686 (balance pill morph) | status-bar strip (y 0–~60) is present but EMPTY — plain action-bar blue (#527DA3-ish), no time/icons |
| theme | light (day). Settings: grouped iOS style, #EFEFF4 background. Chat: “Math” pattern wallpaper on a blue→green gradient | light (day), classic blue action bar, same Math wallpaper |
| seam (first vs last) | 2.14366 | 1.35203 |
| loop clean | NO by threshold (>0.5). Visually it is designed to loop (the last frame is the start screen) but frame 989 is still the tail of a cube rotation (motion 1.65, slightly soft/offset), so there is a small jump to frame 0 | NO by threshold (1.35), same cause (motion 1.32 at frame 989) |

Placement fact CONFIRMED for both: top part of the screen (status bar → nav bar → content).

## 3. Timeline

Tap indicator style (both platforms, identical): a translucent light-blue ring (stroke ≈ 40–60 px, colour ≈ #B8D2F2 at ~60 % opacity,
outer diameter grows to ≈ 300 px), it fades in large ~20 frames before the touch, contracts to ≈ 90–120 px at the moment of
touch-down (that is when the app reacts), then expands and fades out over ~15–20 frames. During a drag the small ring follows the finger.

### iOS

| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 7 | 8 | Static hold: Privacy → Messages, ✓ Everybody | no | nothing |
| 2 | 8 | 0.133 | 47 | 40 | Tap “My Contacts and Premium Users”: ring appears (8), grows (~18), contracts (~28 = touch-down, row highlight grey 28–36), checkmark fades out of Everybody and draws in on row 2 (30–40), highlight fades, ring expands/fades (30–46) | YES — ring centred ≈ (360, 375) on row “My Contacts and Premium Users” | tap ring, row highlight, checkmarks |
| 3 | 48 | 0.800 | 59 | 12 | Hold, ✓ My Contacts and Premium Users | no | nothing |
| 4 | 60 | 1.000 | 90 | 31 | 3D CUBE rotation (vertical axis) to the left: settings face turns away to the left, chat face comes in from the right; black background; peak speed ~frame 74; ease in/out | no | whole screen (post-production cube) |
| 5 | 91 | 1.517 | 178 | 88 | Hold on Alice’s chat (non-premium sender view): lock card “Subscribe to **Premium** to message **Alice**.” + “Get Premium” button with twinkling sparkles; the lock glyph shackle animates open→closed (open ~96–125, closed ≥132) | no | lock icon shackle (tiny, ~frames 100–127), sparkles on button |
| 6 | 180 | 3.000 | 210 | 31 | Cube rotation back (to the right): chat face leaves to the right, settings face enters from the left | no | whole screen |
| 7 | 211 | 3.517 | 216 | 6 | Hold settings, ✓ My Contacts… | no | nothing |
| 8 | 217 | 3.617 | 259 | 43 | Tap “Charge for Messages”: ring 217–239, touch-down ≈239, checkmark moves to row 3 (240–252), footer text crossfades to the charge footer and the new sections (price slider, EXCEPTIONS/Remove Fee) fade/blur in below (240–259), “What is Telegram Premium?” fades out | YES — ring ≈ (360, 455) on “Charge for Messages” | ring, checkmarks, footer text, new sections (blur→sharp) |
| 9 | 260 | 4.333 | 276 | 17 | Hold: ✓ Charge for Messages, slider at 750 Stars ≈$10.0 | no | nothing |
| 10 | 277 | 4.617 | 300 | 24 | Press on slider knob (ring grows then contracts onto the knob, touch-down ≈ 300) | YES — ring on slider knob ≈ (355, 760) | ring |
| 11 | 300 | 5.000 | 347 | 48 | Drag knob left from ≈x355 to ≈x245; label changes “750 Stars ≈$10.0” → “100 Stars ≈$1.29” with a vertical blur crossfade at ~310–320; footer value “(≈$10.0)”→“(≈$1.29)” crossfades at the same time; ring follows the knob, then expands/fades (331–347) | YES — small ring following knob | knob, filled track, value label, footer number, ring |
| 12 | 348 | 5.800 | 389 | 42 | Hold at 100 Stars | no | nothing |
| 13 | 390 | 6.500 | 420 | 31 | Cube rotation to the left into Alice’s chat (now paid): card “**Alice** charges ⭐**100** for each message.” + “Buy Stars”; input “Message for ⭐100” | no | whole screen |
| 14 | 421 | 7.017 | 427 | 7 | Hold (the gold star in the placeholder already starts morphing toward the paper-plane shape ≈424) | no | nothing (star in placeholder is gold/colour) |
| 15 | 428 | 7.133 | 535 | 108 | Placeholder emphasis effect (post-production look; motion ramps up slowly from 429, crosses 0.3 only at ≈441, peak ≈450–455): the gold star in “Message for ⭐100” turns into a paper-plane emoji, star/confetti particles burst out of the field, placeholder text grows to bold orange/gold large type (~460–490), then squashes back (490–515) to normal grey “Message for ★100” (grey star). Lock card shackle animates open/closed meanwhile | no | placeholder text (scale/colour), emoji star→plane, particle stars, lock shackle |
| 16 | 536 | 8.933 | 539 | 4 | Hold | no | nothing |
| 17 | 540 | 9.000 | 563 | 24 | “Typing”: text reveals word-by-word with a left-to-right blur-in (no keyboard shown): “Hi! I just wanted to say that / I love your channel!”; field grows to 2 lines; mic button morphs into blue pill “★100” (540–548); sticker icon → smiley icon | no | input text, field height, send pill |
| 18 | 564 | 9.400 | 585 | 22 | Tap “★100” send pill: ring appears ≈566, contracts ≈584 | YES — ring on “★100” pill ≈ (650, 1030) | ring |
| 19 | 585 | 9.750 | 612 | 28 | Confirm Payment alert scales/fades in from the lock card centre (585–600), background dims; a black Dynamic Island appears at the top (586) and drips down, morphing (586–600) into a white pill “Your balance is ⭐9500 / Get More Stars >” (600–612) | no (ring finishing) | alert, dim, Dynamic Island/pill morph |
| 20 | 613 | 10.217 | 652 | 40 | Hold on alert: “Confirm Payment … ✓ Don’t ask again / Pay for 1 message / Cancel” | no | nothing |
| 21 | 653 | 10.883 | 675 | 23 | Tap “Pay for 1 message”: ring 653–675, button highlight at touch-down ≈ 674 | YES — ring ≈ (360, 627) on “Pay for 1 message” | ring, button highlight |
| 22 | 676 | 11.267 | 686 | 11 | Alert, balance pill and Dynamic Island dissolve (crossfade); dim removed; lock card disappears; outgoing bubble “Hi! I just wanted to say that / I love your channel!” appears at bottom with “Today” date chip; input resets to “Message for ★100” | no | alert, pill, island, bubble, card |
| 23 | 687 | 11.450 | 705 | 19 | Star send effect starts at the send button (golden star with halo), bubble gets “9:41 ✓✓” | no | star particle, bubble status |
| 24 | 706 | 11.767 | 765 | 60 | Incoming “Thanks so much 9:41” + animated sticker (husky blowing kisses with hearts) arrive, pushing the bubble up; 3D golden stars + chevron “paper-plane” shapes fly from the outgoing bubble up-right to Alice’s avatar (706–760) | no | messages list scroll, sticker animation, flying stars |
| 25 | 766 | 12.767 | 805 | 40 | Avatar burst (stars/confetti ring around avatar, 756–830); second “typing” reveal “I’m from Italy, I hope you come / make a video here soon” (780–805), send pill “★100” appears | no | avatar burst, sticker loop, input text, send pill |
| 26 | 806 | 13.433 | 825 | 20 | Tap “★100” (ring ≈806, touch-down ≈825) | YES — ring on “★100” ≈ (650, 1030) | ring, sticker loop |
| 27 | 826 | 13.767 | 845 | 20 | No alert (Don’t ask again). Dark toast slides down from under the nav bar: animated star icon + “Message sent!” / “You paid 100 stars.” + “Undo”; outgoing bubble “I’m from Italy…” appears, list scrolls up | no | toast, bubble, list |
| 28 | 846 | 14.100 | 869 | 24 | Star send effect from send button over the new bubble; toast star icon animates | no | stars, toast icon, sticker |
| 29 | 870 | 14.500 | 959 | 90 | Incoming “This summer, I promise! 9:41” arrives (870), list scrolls; flying stars go to the avatar (870–905); avatar burst (905–960); toast stays; sticker keeps looping | no | list, stars, avatar burst, sticker, toast icon |
| 30 | 960 | 16.000 | 989 | 30 | Cube rotation to the right back to Privacy → Messages in the INITIAL state (✓ Everybody, short footer); last frame 989 still slightly in motion (1.65) | no | whole screen |

### Android

Timing is identical to iOS within ±1 frame (same edit). Differences only in UI.

| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 6 | 7 | Hold: Messages, ◉ Everybody | no | nothing |
| 2 | 7 | 0.117 | 48 | 42 | Tap “My Contacts and Premium users”: ring 7–28, row ripple/highlight ~28–40, radio animates Everybody→row 2 (~34–40), ring fades (30–47) | YES — ring ≈ (360, 370) on row 2 | ring, ripple, radio buttons |
| 3 | 49 | 0.817 | 59 | 11 | Hold | no | nothing |
| 4 | 60 | 1.000 | 90 | 31 | Cube rotation left to chat | no | whole screen |
| 5 | 91 | 1.517 | 179 | 89 | Hold on chat: “Subscribe to **Premium** to message **Alice**.” + “Get Premium”; lock shackle opens ~120–150 and closes again | no | lock shackle, sparkles |
| 6 | 180 | 3.000 | 210 | 31 | Cube rotation right to settings (motion 181–210, same as iOS) | no | whole screen |
| 7 | 211 | 3.517 | 216 | 6 | Hold | no | nothing |
| 8 | 217 | 3.617 | 255 | 39 | Tap “Charge for Messages” (touch-down ≈239): radio moves to row 3, footer replaced by charge footer, “Set your price per message” slider + “Exception / Remove Fee  1 user” fade in (240–255) | YES — ring ≈ (360, 465) | ring, radios, sections |
| 9 | 256 | 4.267 | 276 | 21 | Hold at 750 Stars | no | nothing |
| 10 | 277 | 4.617 | 300 | 24 | Press on slider knob | YES — ring on knob ≈ (360, 788) | ring |
| 11 | 300 | 5.000 | 348 | 49 | Drag knob left to ≈x245; label “750 Stars”→“100 Stars” crossfade (~310–320, blue label above track); footer “(~10.0$)”→“(~1.29$)” | YES — ring follows knob | knob, track, label, footer, ring |
| 12 | 349 | 5.817 | 389 | 41 | Hold | no | nothing |
| 13 | 390 | 6.500 | 420 | 31 | Cube rotation left to paid chat (“Alice charges ⭐100 for each message.” / “Buy Stars”) | no | whole screen |
| 14 | 421 | 7.017 | 427 | 7 | Hold | no | nothing |
| 15 | 428 | 7.133 | 535 | 108 | Same placeholder emphasis effect on “Message for ⭐100” (motion crosses 0.3 at ≈440) | no | placeholder, particles |
| 16 | 536 | 8.933 | 539 | 4 | Hold | no | nothing |
| 17 | 540 | 9.000 | 562 | 23 | Typing reveal “Hi! I just wanted to say that / I love your channel!”; camera+clip icons replaced by blue pill “★100” | no | text, pill |
| 18 | 563 | 9.383 | 585 | 23 | Tap “★100” pill | YES — ring ≈ (650, 1025) | ring |
| 19 | 586 | 9.767 | 615 | 30 | Confirm Payment dialog grows down from the top (587–600, white sheet expanding from just under the action bar, white strip at y≈170 at frame 588); dim; dark pill “Your balance is ⭐9000 / Get More Stars >” blurs in under the action bar (600–612) | no | dialog, dim, balance pill |
| 20 | 616 | 10.267 | 651 | 36 | Hold on dialog | no | nothing |
| 21 | 652 | 10.867 | 675 | 24 | Tap “Pay for 1 Message” (right text button) | YES — ring ≈ (485, 693) | ring |
| 22 | 676 | 11.267 | 686 | 11 | Dialog + pill dissolve, bubble appears with “Today” | no | dialog, bubble |
| 23 | 687 | 11.450 | 705 | 19 | Star send effect, ✓✓ 10:30 | no | star |
| 24 | 706 | 11.767 | 765 | 60 | Incoming “Thanks so much 10:30” + husky sticker; stars fly up-LEFT to the avatar (avatar is at the left of the action bar) | no | list, sticker, stars |
| 25 | 766 | 12.767 | 805 | 40 | Avatar burst (left), second typing reveal | no | burst, text, pill |
| 26 | 806 | 13.433 | 825 | 20 | Tap “★100” | YES — ring ≈ (650, 1025) | ring |
| 27 | 826 | 13.767 | 845 | 20 | Toast “Message sent! / You paid 100 stars. / Undo” slides down; bubble sent | no | toast, bubble |
| 28 | 846 | 14.100 | 868 | 23 | Star send effect | no | stars |
| 29 | 869 | 14.483 | 959 | 91 | Incoming “This summer, I promise! 10:30”; stars to avatar; avatar burst | no | list, stars, burst |
| 30 | 960 | 16.000 | 989 | 30 | Cube rotation right back to Messages with ◉ Everybody (frame 989 motion 1.32) | no | whole screen |

## 4. Screens & UI

Screen order (both): A. Privacy → Messages (Everybody) → A' (My Contacts…) → B. Chat with Alice, premium-locked → A' → A'' (Charge for
Messages, slider) → C. Chat with Alice, paid (lock card) → C + Confirm Payment alert + balance pill → D. Chat with messages + toast → A.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar | iOS |
| Back | ui | nav bar back button (chevron) | iOS |
| Messages | ui | nav bar title (iOS centred; Android left, white on blue, ← and ✓ icons) | both |
| WHO CAN SEND ME MESSAGES | ui | section header (no “?” in the clip) | iOS |
| Who can send me messages? | ui | section header (blue) | Android |
| Everybody | ui | option row 1 | both |
| My Contacts and Premium Users | ui | option row 2 | iOS |
| My Contacts and Premium users | ui | option row 2 | Android |
| Charge for Messages | ui | option row 3 | both |
| You can restrict messages from users who are not in your contacts and don't have Premium. | ui | footer (Everybody / My Contacts states) | both |
| What is Telegram Premium? | ui (link) | footer link | both |
| Charge a fee for messages from people outide your contacts or those you haven't messaged first. | ui (typo “outide” is the real iOS string) | footer under options when Charge selected | iOS |
| Charge a fee for messages from people outside your contacts or those you haven't messaged first. | ui | same | Android |
| SET YOUR PRICE PER MESSAGE | ui | section header | iOS |
| Set your price per message | ui | section header (blue) | Android |
| 1 / 10,000 | ui | slider min / max labels | both |
| 750 Stars ≈$10.0 → 100 Stars ≈$1.29 | ui (value) | slider value label (iOS: black “N Stars” + grey “≈$x”) | iOS |
| 750 Stars → 100 Stars | ui (value) | slider value label (blue, small) | Android |
| Your will receive 85% of the selected fee (≈$10.0) for each incoming message. / (≈$1.29) | ui (typo “Your will” is the real iOS string) | footer under slider | iOS |
| You will receive 85%% of the selected fee (~10.0$) for each incoming message. / (~1.29$) | ui (bug “85%%” visible) | footer under slider | Android |
| EXCEPTIONS | ui | section header | iOS |
| Exception | ui | section header (blue) | Android |
| Remove Fee | ui | row | both |
| 5 > | content (count of exceptions) | Remove Fee row value | iOS |
| 1 user | content (count) | Remove Fee row value (half cropped at the bottom edge) | Android |
| 8 | content (unread counter) | blue badge next to back chevron in chat | iOS |
| Alice | content (name) | chat title (+ blue Premium star on iOS, white/grey star on Android) | both |
| online | ui | chat subtitle | both |
| Subscribe to **Premium** to message **Alice**. | ui (with name) | lock card in empty chat | both |
| Get Premium | ui | button in lock card (sparkle particles) | both |
| Alice only accepts messages from Premium users. | ui (with name) | bottom restricted panel (replaces input) | both |
| Learn more... | ui (link) | bottom restricted panel | both |
| **Alice** charges ⭐**100** for each message. | ui (with name, number) | lock card in paid chat | both |
| Buy Stars | ui | lock card button | both |
| Message for ⭐100 | ui (with number) | input placeholder (star gold at first, grey afterwards) | both |
| Hi! I just wanted to say that I love your channel! | content | typed text, then outgoing bubble (2 lines) | both |
| ★100 | ui | blue send pill replacing send button | both |
| Your balance is ⭐9500 / Get More Stars > | ui + content (balance 9500) | white pill under Dynamic Island | iOS |
| Your balance is ⭐9000 / Get More Stars > | ui + content (balance 9000) | dark pill under action bar | Android |
| Confirm Payment | ui | alert title | both |
| **Alice** charges **100 Stars** per incoming message. Would you like to pay **100 Stars** to send one message? | ui | alert text | iOS |
| **Alice** charges **100 Stars** per message. Would you like to pay **100 Stars** to send **1** message? | ui | alert text | Android |
| Don’t ask again (checked, blue round check; typographic apostrophe ’) | ui | alert checkbox | iOS |
| Don’t ask me again (checked, blue square checkbox; typographic apostrophe ’) | ui | dialog checkbox | Android |
| Pay for 1 message | ui | alert primary button (bold blue) | iOS |
| Pay for 1 Message | ui | dialog positive button | Android |
| Cancel | ui | alert/dialog button | both |
| Today | ui | date chip | both |
| 9:41 ✓✓ / 10:30 ✓✓ | content (time) | bubble timestamps (iOS 9:41, Android 10:30) | iOS / Android |
| Thanks so much | content | incoming bubble | both |
| (sticker) | content | incoming animated sticker | both |
| I'm from Italy, I hope you come make a video here soon | content | 2nd typed text / outgoing bubble | both |
| Message sent! | ui | toast title | both |
| You paid 100 stars. | ui | toast subtitle | both |
| Undo | ui | toast action (blue) | both |
| This summer, I promise! | content | incoming bubble | both |

UI elements: iOS input bar = paperclip (left), rounded field with placeholder, sticker icon (circle with peeled corner) inside the field,
mic (right); when text present: smiley icon in field + blue “★100” pill. Android input bar = smiley (left), placeholder, paperclip,
camera (right); with text: blue “★100” pill. Android chat action bar: ←, round avatar, “Alice ★”, “online”, ⋮. iOS chat nav: < 8 badge,
centred “Alice ★ / online”, avatar right. No keyboard is ever shown (typing is a reveal effect).

## 5. Assets

| type | description | animated | where | platform | bundled vs custom |
|---|---|---|---|---|---|
| avatar | “Alice”: photo of a young woman, long brown/auburn hair, head slightly tilted, warm light, teal/cyan background edge | no | chat header (iOS right, Android left) | both | custom content (photo needed) |
| wallpaper | Telegram “Math” pattern (formulas, geometry doodles) over blue (top-left) → green (right) → yellow-green (bottom-right) gradient | no (static) | chat background | both | Telegram bundled pattern wallpaper (exact pattern/colour preset must be selected) |
| sticker | blue-grey husky/wolf cub blowing a kiss, red hearts popping | yes (TGS loop) | incoming message after “Thanks so much” | both | custom content from a public sticker pack (pack name unknown — must be identified) |
| icon | lock-in-speech-bubble glyph in a darker circle, shackle open/close animation | yes | lock card | both | app bundled |
| icon | sparkles/twinkles on Get Premium / Buy Stars button | yes | lock card button | both | app bundled |
| icon | Premium star (blue on iOS, white-grey on Android) next to name | no | chat title | both | app bundled (requires Alice to be Premium) |
| custom emoji / icon | Star icon in “⭐100” texts (WHITE ★ in the lock-card text “Alice charges ★100”, gold star in the balance pill and in the placeholder before the effect, grey ★ in the placeholder afterwards, white ★ in the send pill; the alert text has no glyph, it says “100 Stars”) | no | card, placeholder, pill, balance | both | app bundled |
| effect | placeholder emphasis: star→paper-plane emoji, particle stars/confetti, enlarged gold text | yes | input field 428–535 | both | NOT known to exist in the app — likely post-production overlay; unknown |
| effect | flying 3D golden stars with halo + chevron shapes from the sent bubble to the avatar, and a stars/confetti burst around the avatar | yes | after each paid send | both | unknown; looks like Telegram's star reaction effect assets (iOS `submodules/TelegramUI/Resources/Animations/star_up/*.tgs`) composited in post; whether the app plays it for paid messages is unknown |
| icon | animated star with halo ring in toast | yes | “Message sent!” toast | both | app bundled (likely) |
| icon | Dynamic Island morph into balance pill | yes | top, 586–686 | iOS | app/system behaviour on iPhone with island (the rest of the clip shows no island — inconsistency) |
| tap indicator | translucent light-blue ring | yes | all taps | both | post-production overlay (must be reproduced) |
| transition | 3D cube rotation with black background | yes | 4 times | both | post-production |

## 6. Loop

Seam: iOS 2.14, Android 1.35 → not a perfect loop by the ≤0.5 rule. First frame = Messages screen, ✓/◉ Everybody, short footer.
The last frame (989) is the same screen and same state but still finishing the cube rotation (motion ≈1.3–1.7), so the image is
slightly offset/soft. The scenario itself already loops: the end state equals the start state because the final cube rotation lands on
a *reset* settings screen (Everybody selected), not on the state left at frame 389 (Charge for Messages, 100 Stars).
For the remake: (1) end the last transition exactly at the start screen and add ≥2 static frames before the cut so frame 989 equals
frame 0 pixel-for-pixel; (2) reset the setting to Everybody (and the slider back to 750) and remove the price sections before the last
transition (or render the final face from the same recording as frame 0); (3) the chat must also be reset between loops (no messages,
lock card), which is natural because chat faces are separate shots. Status bar time must be constant (9:41 iOS / fixed time Android).

## 7. iOS vs Android

- Scenario, order, and timing are the same edit (beats within ±1–2 frames).
- Status bar: iOS shows 9:41 + icons; Android shows an empty blue strip (no clock/icons).
- Nav: iOS centred title, “< Back”; Android left title with ← and a ✓ (save) action. Chat: iOS “< 8” badge + avatar right; Android ← + avatar left + ⋮.
- Selection control: iOS checkmark; Android radio buttons.
- Wording: “Users” vs “users”; section header caps (iOS) vs sentence case with “?” (Android); Android footer “85%%” and “(~10.0$)”, iOS “Your will … (≈$10.0)”; iOS “outide”; iOS slider label “750 Stars ≈$10.0” (with USD) vs Android “750 Stars” only; “EXCEPTIONS / 5” vs “Exception / 1 user”.
- Alert: iOS centred alert with stacked buttons “Pay for 1 message” / “Cancel”, text “per incoming message … send one message?”, round check “Don't ask again”; Android dialog left-aligned, square checkbox “Don't ask me again”, buttons “Cancel  Pay for 1 Message” on one row, text “per message … send 1 message?”.
- Balance: iOS 9500 (white pill from Dynamic Island); Android 9000 (dark pill under action bar).
- Timestamps: 9:41 vs 10:30.
- Input bar icons: iOS clip / sticker / mic; Android smiley / clip / camera.
- Flying stars go to top-right avatar (iOS) vs top-left avatar (Android).

## 8. Old-design elements

- iOS: pre-iOS-26 UI: opaque light nav bar with “< Back” text, flat grouped list cards, classic input panel (paperclip, rounded field, sticker icon, mic). Current Telegram iOS uses the new “glass” design (floating glass nav buttons, glass input panel/capsules, updated back button with no text, new alert style). Exact current look must be checked in telegram-ios-master.
- iOS strings changed in the current lang pack: header now “WHO CAN SEND ME MESSAGES?”; footer now “You can restrict incoming messages to only contacts and Premium users.”; button “Pay for 1 Message”; toast title key “Message Sent” and text “You paid %@” (“100 Stars”); restricted panel “Only Premium users can message Alice.”; toast in clip “Message sent! / You paid 100 stars.” is the Android wording.
- Android: old blue action bar (#527DA3), radio rows, grey footer cells, AlertDialog style, old input bar. Current tmessages-beta may differ (new header blur/colours, updated dialogs); footer now “You can restrict incoming messages to only contacts and Premium users.” + bold link. Unknown details until recorded.
- No Dynamic Island in the iOS clip except the balance morph; current target devices (iPhone 18 Pro) have an island — status bar should be standard.
- Bubble shapes/tails, toast style, date chip, lock card style may have changed — UNKNOWN until checked in current builds.
- Placeholder emphasis effect, flying stars, avatar burst, tap rings, cube transitions are post-production (not app design).

## 9. Demo-mode requirements

Seed offline (both apps, two device roles are simulated in one build):
- Own account (privacy owner): Premium active (required for “My Contacts and Premium Users” and Charge for Messages); privacy “messages” = Everybody at start; paid-message price 750 Stars initially; Remove Fee exceptions = 5 (iOS) / 1 user (Android).
- Server-config gates: paid messages enabled, `stars_paid_message_amount_max` = 10000, commission 85 % (`stars_paid_message_commission_permille` = 850), USD rate so 750 Stars ≈ $10.0 and 100 Stars ≈ $1.29.
- Sender perspective (second account/state): NOT Premium; Stars balance 9500 (iOS) / 9000 (Android) — use one value in remake; peer “Alice” (Premium, avatar photo, online) with: (1) state “premium required” (empty chat lock card + bottom panel), (2) state “charges 100 Stars” (empty chat lock card + placeholder).
- Chat wallpaper Math pattern + gradient; unread counter 8 (iOS back badge).
- Messages for after send: incoming “Thanks so much”, incoming sticker (husky kiss), incoming “This summer, I promise!”, fixed timestamps.
Offline functionality: privacy screen selection + slider; paid send flow (send pill, Confirm Payment alert with Don't ask again, balance pill, “Message sent!” toast with Undo) must work without network and must deduct locally; scripted incoming replies.
Scripted interactions (frame = touch-down): tap row 2 @~28; tap Charge row @~239; press slider @~300, drag to 100 Stars until ~347; type text 1 (540–563, use instant/“reveal” insertion); tap ★100 @~584; tap Pay for 1 message @~675; incoming reply+sticker @~706; type text 2 (780–805); tap ★100 @~825; incoming text @~870. Cube transitions/tap rings/star effects are done in post (or a demo-mode overlay).

## 10. Localization

UI strings (from language packs; iOS keys found in `Telegram-iOS/en.lproj/Localizable.strings`, Android in `values/strings.xml`):
Privacy.Messages.Title / PrivacyMessages “Messages”; Privacy.Messages.SectionTitle / PrivacyMessagesTitle; Privacy.Messages.ValueEveryone;
Privacy.Messages.ValueContactsAndPremium / PrivacyMessagesContactsAndPremium; Privacy.Messages.ChargeForMessages / PrivateMessagesChargePrice;
Privacy.Messages.SectionFooter / PrivacyMessagesInfo; Privacy.Messages.PremiumInfoFooter; Privacy.Messages.ChargeForMessagesInfo /
PrivateMessagesChargePriceInfo; Privacy.Messages.MessagePrice / PrivateMessagesPriceHeader; Privacy.Messages.Stars_any (“%@ Stars”);
Privacy.Messages.MessagePriceInfo / PrivateMessagesPriceInfo; Privacy.Messages.RemoveFeeHeader / PrivateMessagesExceptionsHeader;
Privacy.Messages.RemoveFee / PrivateMessagesExceptions; Common.Back; “online”; Chat.EmptyStateMessagingRestrictedToPremium.Text /
MessageLockedPremium; Chat.EmptyStateMessagingRestrictedToPremium.Action (“Get Premium”); Chat.MessagingRestrictedPlaceholder (+Action
“Learn more...”); Chat.EmptyStatePaidMessaging.Text / MessageLockedStars; Chat.EmptyStatePaidMessaging.Action / MessageStarsUnlock;
Chat.InputTextPaidMessagePlaceholder (“Message for %@”); StarsBalance.YourBalance / Gift2MessageStarsInfo; StarsBalance.GetMoreStars /
Gift2MessageStarsInfoLink; Chat.PaidMessage.Confirm.* / MessageLockedStarsConfirm*; Chat.PaidMessage.Sent.* / PaidMessageSentTitleOne,
PaidMessageSentSubtitle_*; Undo; “Today”; number formats (10,000; ≈$1.29).
Content strings (per language): Alice (name); “Hi! I just wanted to say that I love your channel!”; “Thanks so much”; “I'm from Italy, I hope you come make a video here soon”; “This summer, I promise!”; counters (8, 5 / 1 user, 9500/9000, 100, 750); currency.
Timing notes: the two typed messages must fit 2 lines in the input and bubble (long languages — de, ru, uk, it — may wrap to 3 lines and change the bubble/scroll layout); “My Contacts and Premium Users” and the charge footer may wrap differently and move the slider section; the alert text may add lines and push buttons; the typing reveal duration (24 / 26 frames) should stay fixed regardless of length; “Pay for 1 message” button tap position depends on alert layout.

## 11. Verification

Independent check against the frames, `motion.csv`, `seam.txt`, `first.png`/`last.png` and ffprobe of both originals.

**Checked**
- ffprobe (both): 720×1070, yuv420p, 60/1 fps, `nb_frames` = 990 and `-count_frames` = 990, duration 16.500 s. `motion.csv` has 989 diff rows (pts 0.0167…16.483), so there are 990 frames (0…989).
- Motion onsets (value > 0.3 after ≥ 10 frames below 0.3):
  - iOS: 61, 181, 279, 391, 441, 541, 586, 655.
  - Android: 61, 181, 279, 315, 391, 440, 541, 587, 655, 668.
  - Each onset matches a timeline row: cube rotations at 60/180/390, slider press at 277, typing at 540, alert at 585/586 and the Pay tap at 653/652.
  - Android 315 is the slider value crossfade inside row 11. Android 668 is the second (contracting) hump of the Pay-tap ring inside row 21.
  - 440/441 is the placeholder effect (row 15). Motion starts at 429 but ramps slowly, so the threshold is crossed only about 12 frames after the row start. The row start is correct.
  - Taps at 8 and 217 come after fewer than 10 quiet frames, so the detector does not flag them. Their rings show in motion from 8–9 and 218–219, which matches rows 2 and 8.
  - The big non-onset jumps also match their rows: 677, 707, 767, 827, 871 and 961.
  - All hold rows are quiet (< 0.3).
- Strings were compared verbatim on native frames 0, 30, 264, 354, 426, 588, 642, 762, 840, 954 and the first/last frames, plus sheet_001 on iOS. Everything matched the table except the apostrophe (see below). This includes the real typos “outide” and “Your will” on iOS and “85%%” on Android.
- Region, status bar and theme:
  - Both show the top of the screen with rounded black corners.
  - iOS has a 9:41 status bar with signal, Wi-Fi and battery. The Dynamic Island appears only at 586–686 and drips into the white balance pill.
  - The Android status-bar strip is empty and the same blue as the action bar.
  - Both are in light theme.
- Seam: iOS 2.14366 and Android 1.35203, which matches `seam.txt`. The first and last frames show the same Everybody screen, and the last frame is still in motion.
- Tap and slider coordinates were checked on the frames: iOS knob ≈ (357,760) → (245,760), Android knob ≈ (360,788) → (245,788), iOS Pay button y≈627, Android “Pay for 1 Message” ≈ (485,693).
- Lock shackle: on iOS it is open at 96–120 and closed at ≥132. On Android it is open at 150.
- iOS vs Android differences were spot-checked on paired frames: checkmark vs radio, header case, balance 9500 vs 9000 and white vs dark pill, alert layout and text, 9:41 vs 10:30, input icons, and avatar right vs left. All were confirmed.
- Assets: nothing missing. Avatar (teal edge), Math wallpaper, husky sticker, lock icon, sparkles, Premium star, toast star with halo ring, flying and burst stars, paper-plane emoji in the effect, Dynamic Island, tap ring, cube transition and the “8” badge are all listed.

**Wrong → corrected**
1. Frame count: 989 (0…988, 16.483 s) → **990 (0…989, 16.500 s)**. Fixed in the header, the format table, loop rows, the final timeline rows (now end at 989, 30 frames) and section 6.
2. iOS row 6 started at 179 → **180** (first moving frame 180–181).
3. Android row 5 ended at 177 → **179**. Android row 6 was 178–212 → **180–210** (identical to iOS). Android row 7 was 213 → **211**.
4. Android row 8 ended at 257 → **255**, and row 9 started at 258 → **256**. Motion drops to 0.06 at 256.
5. The Android dialog origin “y≈95” is wrong: at frame 588 the growing white strip is at y≈170, just under the action bar.
6. “Don't” → **“Don’t”** (typographic apostrophe) in both the iOS “Don’t ask again” and the Android “Don’t ask me again”.
7. Star glyph colours: the lock-card star in “Alice charges ★100” is **white**, not gold. Gold appears only in the balance pill and in the initial placeholder.
8. Row 14 note: the placeholder star already starts morphing at ≈424. Row 15 note: the motion ramp crosses the threshold only at ≈440.

**Not changed (unverifiable from frames):** the sticker pack name, the post-production status of the effects, and the localisation keys.

**Summary-JSON note:** the structured summary has the same frame-count error. It should read frames = 990, duration 16.5 s, last frame 989.

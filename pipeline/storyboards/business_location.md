# business_location — storyboard (iOS + Android)

Source clips: `premium_promo_videos/ios/business_location.mp4`, `premium_promo_videos/android/business_location.mp4`.
All frame numbers are SOURCE frame indices at 60 fps. motion.csv line k = diff of frame k vs frame k-1.

## 1. Summary

The clip demonstrates the Telegram Business **Location** feature: a business account ("Sweet Bakery 🍰") shows its address on its profile, with a small map thumbnail next to it. The clip opens on the business's profile, already scrolled so the header is collapsed and the info block (bio / business hours / location) plus the shared-media tabs and three cake photos are visible. A tap indicator lands on the map thumbnail. The thumbnail then expands, zoom-style, into the full-screen **Location** map screen: a pin on a marina map, plus a bottom panel (iOS: "Location · 3,3 kilometres away" with car, transit and walking ETA pills; Android: avatar + "Sweet Bakery 🍰 · 479 m away" + a "Directions" button). The map holds for about 1.7 s, then shrinks back into the thumbnail, and the profile holds until the loop point. The viewer should notice that a business can show its address on its profile and that one tap opens it on a map with directions. The two platforms tell the same story with identical timing.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 3.500 s |
| frame count | 210 (0–209) |
| fps | 60 |
| region | TOP of the phone screen (status bar, nav bar, content). The bottom of the phone is cut off. Confirms the placement fact. |
| status bar | visible: "9:41", 4-bar cellular, Wi-Fi, full battery (black glyphs). No other icons. |
| theme | light (day, classic) |
| seam (first vs last) | 0.271 (no pixel differs by more than 8/255, so this is codec noise only) |
| loop clean | yes |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 3.500 s |
| frame count | 210 (0–209) |
| fps | 60 |
| region | TOP of the phone screen. The bottom is cut off. Confirms the placement fact. |
| status bar | NOT rendered. The status bar area (about 50 px band at the top) is present but empty: blue (header colour) on the profile, white on the Location screen. There is no time, Wi-Fi or battery. |
| theme | light (default blue theme) |
| seam | 0.238 (no pixel differs by more than 8/255) |
| loop clean | yes |

Target for the remake (from the user's request): output 780 × 1170, with the screen rendered at 402 pt width on both platforms. The originals are 720 × 1070 (aspect 0.673; the target is 0.667). The new top clips must show a standard status bar, which the Android original lacks.

## 3. Timeline

Both platforms share the same frame-exact structure (motion curves coincide within ±1 frame).

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 5 | 6 f / 0.10 s | Static hold on the Sweet Bakery profile (collapsed header; bio, business hours and location card; Posts/Media/… tabs; 3 cake photos). | no | nothing |
| 2 | 6 | 0.100 | 20 | 15 f / 0.25 s | A tap-indicator ring fades in centred on the location map thumbnail (centre ≈ x 617, y 615 px of the 720 px frame, i.e. about x 344 pt, y 343 pt on a 402 pt-wide screen; the thumbnail itself is about 120 × 120 px ≈ 67 pt) and expands to its maximum size (outer radius ≈ 120 px) around frame 18–20. | yes: translucent light-blue ring on the map thumbnail (approach) | tap ring (scale up and opacity up) |
| 3 | 21 | 0.350 | 30 | 10 f / 0.17 s | The ring contracts onto the thumbnail and becomes a small filled translucent disc covering the thumbnail (press-down) at frames 29–31. | yes: disc on the map thumbnail (press) | tap ring (scale down, fills in) |
| 4 | 31 | 0.517 | 50 | 20 f / 0.33 s | OPEN. The thumbnail grows into a rounded-corner card that already shows the full Location screen (nav bar "Back / Location / share", map with blue pin, bottom panel). It expands up and to the left from the thumbnail position until it fills the frame (about frame 45–47), then settles (ease-out, last motion at frame 50). The profile behind dims grey. The status bar "9:41" stays on top throughout. On release (frame 32) the tap indicator turns into a ring that expands slightly and fades out over the card's right side, gone by about frame 47. | yes: release ring fading out at the former tap point (right-middle of the screen) | card scale and position (zoom from thumbnail), card corner radius, dim overlay on the profile, map content scaling with the card, release ring (fade out) |
| 5 | 51 | 0.850 | 150 | 100 f / 1.67 s | Static hold on the Location screen. The top corners of the screen still show a large corner radius (about 60–70 px) with grey behind, a leftover of the card transition. Single-frame codec blips only at frames 60 and 120 (≤0.07). | no | nothing |
| 6 | 151 | 2.517 | 169 | 19 f / 0.32 s | CLOSE (reverse of #4). The Location screen shrinks into a rounded card that flies back down-right into the map thumbnail. The card reaches thumbnail size around frame 160–162. The grey dim over the profile fades out until frame 168. No tap indicator is shown (no tap on Back). | no | card scale and position, corner radius, dim overlay fade-out |
| 7 | 170 | 2.833 | 209 | 40 f / 0.67 s | Static hold on the profile, identical to frame 0 (loop point). Periodic 0.02 diffs are encoder noise. | no | nothing |

### Android
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 5 | 6 f / 0.10 s | Static hold on the Sweet Bakery profile (collapsed blue header with avatar; Info block; Posts/Media/… tabs; 3 cake photos). | no | nothing |
| 2 | 6 | 0.100 | 20 | 15 f / 0.25 s | The tap ring fades in centred on the map thumbnail (centre ≈ x 644, y 607 px of the 720 px frame, i.e. about x 360, y 339 on a 402-wide screen; thumbnail ≈ 88 × 88 px) and expands to its maximum around frame 18–20. | yes: light-blue ring on the map thumbnail | tap ring |
| 3 | 21 | 0.350 | 30 | 10 f / 0.17 s | The ring contracts into a filled translucent disc on the thumbnail (press). | yes: disc on the thumbnail | tap ring |
| 4 | 31 | 0.517 | 50 | 20 f / 0.33 s | OPEN. The thumbnail expands into a card showing the Location screen (white toolbar "← Location ⋮", map with red pin, bottom panel with avatar, name, distance and Directions). The card grows up and left until it fills the frame (about frame 45–47), then settles by frame 50. The profile behind dims grey. The release ring fades out over the card's right side by about frame 47. | yes: release ring fading out | card scale and position, dim overlay, release ring |
| 5 | 51 | 0.850 | 150 | 100 f / 1.67 s | Static hold on the Location screen (codec blip at frame 60 only). | no | nothing |
| 6 | 151 | 2.517 | 169 | 19 f / 0.32 s | CLOSE: the card shrinks back into the thumbnail (thumbnail size around frame 160–162) and the dim fades out by frame 168. No tap indicator. | no | card, dim |
| 7 | 170 | 2.833 | 209 | 40 f / 0.67 s | Static hold on the profile, identical to frame 0. | no | nothing |

Both the open and close transitions are hand-made in post (After Effects). The same map image appears on both platforms, the zoom card has rounded corners, and the iOS hold keeps the card's rounded top corners. In the real apps, the location row opens the location screen with the platform's standard navigation push.

## 4. Screens & UI

Screen order (both platforms): Profile of "Sweet Bakery" (collapsed header, scrolled to the business info), then Location map screen, then back to the Profile.

### iOS strings
| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome (system) | status bar, left | iOS |
| Back | ui | nav bar left (blue chevron + text), profile and Location screens | iOS |
| Sweet Bakery | content (name) | nav bar title, profile | iOS |
| 🍰 (shortcake emoji, Apple style, static) | content (emoji after name: either part of the name or an emoji status; cannot be determined from the frames) | right of the nav bar title | iOS |
| last seen just now | ui | nav bar subtitle, profile | iOS |
| bio | ui | label, first row of the info card | iOS |
| Sweet Bakery offers an exquisite selection of handmade cakes, pastries, and breads, crafted using traditional recipes and the finest ingredients. | content (bio) | info card, 4 lines: "Sweet Bakery offers an exquisite selection / of handmade cakes, pastries, and breads, / crafted using traditional recipes and the / finest ingredients." | iOS |
| business hours | ui | label, second row | iOS |
| Open | ui (green) | second row, left | iOS |
| closes in 2 hours | ui (grey) + chevron-down | second row, right | iOS |
| location | ui | label, third row | iOS |
| Bakery Island, Sweet Street, Dubai, UAE | content (address) | third row, 2 lines: "Bakery Island, Sweet Street, / Dubai, UAE" | iOS |
| (map thumbnail) | content | third row, right, rounded square, blue pin | iOS |
| Posts | ui (selected, blue, underline) | shared-media tab bar | iOS |
| Media | ui | tab bar | iOS |
| Files | ui | tab bar | iOS |
| Voice | ui | tab bar | iOS |
| Links | ui | tab bar | iOS |
| GIFs | ui | tab bar | iOS |
| Location | ui | nav bar title, Location screen | iOS |
| (share icon, curved forward arrow) | ui icon | nav bar right, Location screen | iOS |
| Location | ui | bottom panel title, next to the blue pin icon | iOS |
| 3,3 kilometres away | ui + data (distance; note the comma decimal separator) | bottom panel subtitle | iOS |
| 11 min | ui + data | blue pill with car icon | iOS |
| 26 min | ui + data | blue pill with train/transit icon | iOS |
| 58 min | ui + data | blue pill with walking-person icon | iOS |

### Android strings
| text | kind | where | platform |
|---|---|---|---|
| (no status bar content) | — | top band | Android |
| ← | ui icon | header, left (profile and Location) | Android |
| Sweet Bakery | content | profile header title (white, bold), next to the avatar; also the Location bottom panel title | Android |
| 🍰 | content (emoji after name / emoji status; undetermined) | after the name in the header and in the Location panel | Android |
| last seen just now | ui | profile header subtitle | Android |
| ⋮ | ui icon | header right (profile and Location) | Android |
| Info | ui (blue section header) | top of the info block | Android |
| Sweet Bakery offers an exquisite selection of handmade cakes, pastries, and breads, crafted using traditional recipes and the finest ingredients. | content (bio) | same 4-line wrap as iOS | Android |
| Description | ui (grey caption) | under the bio | Android |
| Open | ui (green) | business-hours row value | Android |
| Business hours | ui (grey caption) | under "Open" | Android |
| closes in 2 hours | ui (grey) + chevron-down | business-hours row, right | Android |
| Bakery Island, Sweet Street, Dubai, UAE | content | location row, 2 lines | Android |
| Location | ui (grey caption) | under the address | Android |
| (map thumbnail, red pin) | content | location row, right | Android |
| Posts | ui (selected, blue, underline) | media tabs | Android |
| Media | ui | tabs | Android |
| Files | ui | tabs | Android |
| Links | ui | tabs | Android |
| Voice | ui | tabs | Android |
| M… (cut off at the right edge; probably "Music", not confirmed) | ui | tabs, last | Android |
| Location | ui | toolbar title, Location screen | Android |
| Sweet Bakery 🍰 | content | Location bottom panel, next to the avatar | Android |
| 479 m away | ui + data | Location bottom panel subtitle | Android |
| Directions | ui | full-width button (light periwinkle blue, white text, white diamond turn-right icon) | Android |

UI elements in order of appearance:
- iOS: status bar, then the collapsed profile nav bar (Back · title + subtitle, no avatar, no right button), a grouped rounded info card (3 rows separated by hairlines), the shared-media tab strip, a 3-column photo grid. Then the Location screen: nav bar (Back · Location · share), a full-bleed map with a large blue circular pin (white needle glyph, small tail), and a white bottom panel with rounded top corners (blue circle pin icon, title, subtitle, 3 blue ETA pills).
- Android: the blue collapsed profile header (back, avatar, name + emoji, status, kebab), a white Info section (bio + caption, hours + caption, address + caption + thumbnail), a grey section divider, the tab strip, a 3-column photo grid. Then the Location screen: white toolbar (← Location ⋮), a full-bleed map with a red teardrop pin, and a white bottom panel with rounded top corners (avatar, name + emoji, distance, Directions button).

## 5. Assets

| type | description | animated? | where used | platform | origin |
|---|---|---|---|---|---|
| avatar | Sweet Bakery: a pink/magenta circle with an illustrated slice of layered sponge cake (cream layers, yellow sponge) topped with a red strawberry | no | Android profile header; Android Location panel (iOS shows no avatar in these frames, but the account needs one) | both | custom content |
| emoji | 🍰 shortcake (Apple emoji style) after the name. It may be a premium emoji status (custom emoji) or a plain emoji in the name; cannot be determined. | no (static in all frames) | title (both), Android Location panel | both | Apple emoji set (bundled in Telegram) or a custom emoji status |
| photo | Cake 1: tall white cake with gold pearl dots and a lush crown of pastel flowers (pink, white, green leaves) | no | grid cell 1 (Posts tab) | both | custom content |
| photo | Cake 2: modern two-tone cake (white top, grey/black gradient), geometric white fondant panels, sculpted chocolate/white leaf topper, grey backdrop | no | grid cell 2 | both | custom content |
| photo | Cake 3: white drip cake cut open to show rainbow layers (red/orange/yellow/green/blue/purple), lace-pattern top, pastel flowers | no | grid cell 3 | both | custom content |
| map | Static map imagery, Apple-Maps-like palette (beige land, white roads, light-blue water): a marina with piers at the top and a land peninsula bounded by water to the right/bottom. The SAME image appears on both platforms, in the thumbnail and full screen, so it is composited, not a live Google map on Android. | no | location thumbnail and Location screen | both | custom (real apps: iOS MapKit snapshot / Android map provider; offline needs a cached snapshot or a substituted image) |
| icon | iOS location pin: blue circle with a white needle-pin glyph and a small tail (large on the map, small in the thumbnail and panel) | no | map, thumbnail, bottom panel | iOS | Telegram bundled |
| icon | Android red teardrop map pin with dark centre dot | no | map, thumbnail | Android | Telegram/map bundled |
| icon | ETA icons: car, train (transit), walking person | no | iOS ETA pills | iOS | bundled |
| icon | share (curved arrow), back chevron | no | iOS nav bars | iOS | bundled |
| icon | back arrow, kebab ⋮, Directions diamond turn-right | no | Android | Android | bundled |
| icon | chevron-down next to "closes in 2 hours" | no | hours row | both | bundled |
| overlay | tap indicator: translucent light-blue ring that grows, contracts to a disc (press), then expands and fades (release) | yes | map thumbnail | both | custom overlay (not app UI); must come from the demo-mode touch indicator or post |
| system | iOS status bar glyphs (signal, Wi-Fi, battery) | no | top | iOS | system |
| wallpaper/background | none (profile list background light grey on iOS, white/grey on Android) | — | — | — | — |

No stickers, animated emoji, videos or gifts appear.

## 6. Loop

- Seam: iOS 0.271, Android 0.238. Above-threshold pixel diffs between frame 0 and frames 172–209 are 0 (threshold 8/255), so the residual is codec noise and the loop is perfect.
- The clip ends on the profile in exactly its opening state: the opened screen is closed again (close at 151–169) and then held for 40 frames, while the start holds 6 frames before the tap ring appears. That gives about 46 static frames around the seam.
- The remake must end in the same state it starts in:
  - same profile scroll offset;
  - "Open / closes in 2 hours" fixed (the clock must not cross a minute boundary that changes the text);
  - "last seen just now" fixed;
  - status bar time fixed;
  - no residual dim;
  - the tap ring fully gone;
  - the Location screen fully popped, with no back-swipe shadow and the nav bar title fully restored.

  Closing back to the profile, as the scenario already does, returns it to the start. If the close is done with a real Back tap (recommended, so the close has a cause), that tap's ring must end and fade before the final hold, around frame 165 at the latest.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| timing | open 31–50, hold 51–150, close 151–169 | identical (±1 frame) |
| status bar | 9:41 + signal, Wi-Fi, battery | empty band, no icons |
| profile header | nav bar: "Back", centred "Sweet Bakery 🍰" / "last seen just now"; no avatar | blue bar: ←, avatar, "Sweet Bakery 🍰" / "last seen just now", ⋮ |
| info layout | rounded card, lowercase labels ABOVE values: "bio", "business hours", "location" | "Info" header; captions BELOW values: "Description", "Business hours", "Location" |
| hours row | "Open" + "closes in 2 hours ˅" | same |
| map pin | blue circle pin | red teardrop pin |
| tabs | Posts, Media, Files, Voice, Links, GIFs | Posts, Media, Files, Links, Voice, M… (order differs) |
| Location screen header | Back · "Location" · share icon | ← · "Location" · ⋮ |
| bottom panel | blue pin icon, "Location", "3,3 kilometres away", ETA pills 11 / 26 / 58 min | avatar, "Sweet Bakery 🍰", "479 m away", "Directions" button |
| distance | 3,3 km | 479 m (inconsistent between platforms) |
| iOS hold quirk | rounded top corners visible during the map hold | square/clean |

## 8. Old-design elements (will differ in the current apps)

- The transition itself is hand-made: a zoom from the thumbnail with rounded corners and a dimmed profile. The real apps push the location screen (iOS: horizontal push; Android: the slide/fade used by the current build). The remake must either accept the native push or add a demo-mode custom transition. This is a decision for the user.
- iOS:
  - Classic opaque grey nav bar with a "‹ Back" text button. The current telegram-ios-master may use different nav chrome (e.g. iOS 26 glass buttons); check this in the build.
  - The collapsed profile header shows only name + status, no avatar. The current profile layout may differ (unknown).
  - Lowercase field labels ("bio", "business hours", "location"). Current casing is unknown.
  - Shared-media tab strip styling (blue underline, "Posts" first, GIFs last). The current tab set and order are unknown.
  - Location screen: the bottom panel with "Location" title, distance and ETA pills, and the share icon. The current LocationViewController for a business location may show the venue name/address and different buttons (unknown).
  - Pin style.
  - San Francisco text sizes.
- Android:
  - Collapsed blue ActionBar-style profile header. The current Android profile redesign (2025) has a different header and may show action buttons; unknown how it looks collapsed.
  - "Info" section header and caption-below layout.
  - Grey gap separators.
  - Tab order (Posts, Media, Files, Links, Voice, Music).
  - Location screen: white toolbar, Directions button colour (light periwinkle, looks off-theme), avatar row.
  - The map: Android's real map provider renders a different style from this Apple-style image.
  - No status bar.
- Fonts: SF on iOS, Roboto on Android (expected to be unchanged).
- Exact current visuals cannot be determined from these frames. Verify in the builds.

## 9. Demo-mode requirements

Seed offline:
- Own account: any account. Viewing a business profile does not require Premium, but the paywall context is Premium, so seed Premium status for consistency.
- Peer "Sweet Bakery" (user, Telegram Business):
  - first name "Sweet Bakery", with 🍰 either in the name or as an emoji status;
  - the avatar above;
  - status "last seen just now" (online-recently timestamp, frozen);
  - the bio text;
  - business work hours such that, at the frozen demo clock, it is Open and closes in 2 hours (e.g. demo clock 9:41/10:30 → hours ending about 2 h later; must give exactly "closes in 2 hours");
  - business location: address "Bakery Island, Sweet Street, Dubai, UAE" plus a geo point (marina map).
- Profile posts (pinned stories) with the 3 cake photos so the "Posts" tab is the first tab and shows the grid. Other tabs (Media, Files, Voice, Links, GIFs / Music) must exist: they appear only if there is shared content of those types, so seed at least one item each, or the tab strip will differ.
- Map: an offline map snapshot or tile cache for the thumbnail and the full map (MapKit / Android map provider need network). The demo mode must inject a static map image or a pre-cached region.
- User location must be faked so the distance reads as required (iOS "3,3 kilometres away" in the original; the English remake should use the app's own formatting) and so iOS ETA pills (car 11 min, transit 26 min, walk 58 min) are stubbed. MKDirections ETA needs network and must be mocked. On Android, faked location gives "479 m away".
- Clock frozen (status bar time; hours computation).
- Network-free functionality: open profile, show business info, open the location screen, render the map, distance and ETA.

Scripted interactions (60 fps timeline):
1. Before recording: open the Sweet Bakery profile and scroll so the header is collapsed and the info block starts right under the nav bar (as in frame 0).
2. Frame 6: the tap indicator appears on the location map thumbnail. Hold the press from about frame 21; the press lands at frame 30–31; release at frame 31. Compute the coordinate from the thumbnail's live frame (translations change the layout).
3. Frames 31–50: open the location screen (transition about 0.33 s).
4. Frames 51–150: hold.
5. Frame about 150: close (original: no visible tap). Recommended: a tap on Back (iOS) or ← (Android) with the ring timed so that the press finishes at frame 150 and the ring is gone by about frame 165.
6. Frames 151–169: return to the profile. Frames 170–209: hold.

## 10. Localization

UI strings (from the language pack):
- iOS: Back; last seen just now; bio; business hours; Open; closes in 2 hours; location; Posts; Media; Files; Voice; Links; GIFs; Location (nav title); Location (panel title); "%@ away" with localized kilometre/metre distance formatting ("3,3 kilometres away"); "%d min" ETA format.
- Android: last seen just now; Info; Description; Open; Business hours; closes in 2 hours; Location (caption); Posts; Media; Files; Links; Voice; Music (cut off); Location (toolbar); "479 m away" (distance format); Directions.

Content strings (need a translation per language):
- "Sweet Bakery"
- the bio text
- "Bakery Island, Sweet Street, Dubai, UAE"
- (photos have no text)

Length notes:
- The bio wraps to 4 lines in English; longer languages (de, ru, fr, …) may wrap to 5–6 lines. That pushes the location row and map thumbnail down, and may push the tab strip / photo grid off the top crop. The scroll offset and the tap coordinate must be computed at runtime from element frames.
- "closes in 2 hours" may collide with "Open" or wrap in long languages.
- The address may wrap differently.
- iOS ETA pills widen with longer "min" strings.
- On Android, the tab strip already truncates at "M…". Longer tab names shift which tabs are visible.
- The Android "Directions" button fits easily.
- Timing does not depend on string length (no typing), only on layout positions.

## 11. Verification

Independent check against the frames (sheets, native f_*.jpg frames, motion.csv, seam.txt, ffprobe of both originals, extra crops of frames 18/30/42/47).

What was checked:
- **ffprobe**: both originals are h264, yuv420p, 720 × 1070, 60/1 fps, 210 frames (3.500 s). Matches §2.
- **Seam**: seam.txt iOS 0.271068, Android 0.238290. Matches §2/§6; first.png/last.png both show the profile at rest.
- **Motion onsets** (rule: value > 0.3 after ≥ 10 frames below 0.3):
  - iOS: frame 23 (0.333) and frame 151 (4.150).
  - Android: frame 24 (0.352) and frame 151 (4.828).
  - Frame 23/24 is explained by row 3 (press, start 21, within ±6). Frame 151 is explained by row 6 (close). No unexplained onsets.
  - Rows 2 (ring approach, 6–20) are real motion but stay below the 0.3 threshold (peak 0.20 iOS / 0.17 Android at frames 14–16), so they are not counted as onsets; the ring is clearly visible in frames 12, 18 and 24. The open burst starts at frame 31 (0.999 / 0.947) only 5 frames after the press activity, so by the rule it is not a separate onset, but it is row 4. Rows 1, 5 and 7 are static (hold blips: iOS frames 60 = 0.066 and 120 = 0.045; Android frame 60 = 0.048 only), as stated. The last motion of the close is frame 168 (0.925), dim gone by 169–170. No row lacks motion except the intended holds.
- **Strings** (native frames iOS 0, 24, 90, 156, 168, 180; Android 0, 24, 36, 90, 192, 204): every string in §4 matches verbatim — "9:41", "Back", "Sweet Bakery" + 🍰, "last seen just now", "bio", the 4-line bio, "business hours", "Open", "closes in 2 hours", "location", "Bakery Island, Sweet Street, / Dubai, UAE", tabs "Posts Media Files Voice Links GIFs" (iOS) and "Posts Media Files Links Voice M…" (Android), "Location", "3,3 kilometres away", "11 min / 26 min / 58 min", "Info", "Description", "Business hours", "Location" caption, "479 m away", "Directions".
- **Region / status bar / theme**: iOS top region with 9:41 status bar, light; Android top region, light, the top band has no time or icons (blue on the profile, white on the Location screen). Confirmed.
- **Tap indicator**: ring at max around frame 18 (outer edge well beyond the thumbnail), filled disc on the thumbnail at frame 30, release ring over the map at frame 42, almost gone at frame 47. Centres confirmed at ≈617,615 px (iOS) and ≈644,607 px (Android). No tap on the close.
- **Rounded corners on iOS hold**: confirmed; the pixel at (3,3) of frame 90 is grey #ADADAD behind a large top-corner radius. Android frame 90 has square white corners.
- **Assets**: avatar, 🍰 (Apple-style on both platforms), 3 cake photos, shared marina map image, blue iOS pin / red Android pin, ETA/nav/Directions icons, tap overlay, iOS status-bar glyphs. No omitted asset found (no wallpaper, stickers, videos or extra avatars).
- **iOS vs Android differences** (§7): all spot-checked on the frames and correct.

What was wrong and corrected:
- Row 2 (iOS) gave "about 344 pt × 343 pt", which read like a size. It is the tap-centre coordinate converted to a 402 pt-wide screen (x ≈ 344 pt, y ≈ 343 pt). Rewritten, with the thumbnail size added. The Android row 2 now also gives the converted coordinate (≈ 360, 339) and the thumbnail size.
- No other factual errors were found. Timeline, strings, format, loop and differences stand as written.

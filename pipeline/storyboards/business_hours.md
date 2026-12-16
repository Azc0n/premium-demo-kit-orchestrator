# business_hours — storyboard

Sources: `premium_promo_videos/ios/business_hours.mp4`, `premium_promo_videos/android/business_hours.mp4`. All frame numbers are source frame indices (60 fps). Pixel positions refer to the 720 px wide source.

## 1. Summary

The clip demonstrates **Business Hours** (a Telegram Business feature shown on the Premium paywall). It shows the profile of a business account, "Sweet Bakery", already scrolled so that the info block (bio, business hours, location) sits right under the compact navigation bar. A tap indicator lands on the business-hours row's down-chevron. The row expands with a smooth height animation into the full weekly schedule, starting with today (Wednesday): Wednesday 9–18, Thursday open 24 hours, Friday with two time ranges, Saturday and Sunday closed, Monday 9–18. The chevron flips up. After a hold of about 1.5 s the row collapses back, with no tap indicator this time, and the clip returns to its first frame. The viewer should notice three things: the at-a-glance status ("Open", plus "closes in 2 hours") on a collapsed profile row; that one tap shows the whole week; and that hours can be split ranges, 24 hours or closed.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 3.500 s |
| frame count | 210 (0–209) |
| fps | 60 |
| region | TOP of the screen. Visible from top to bottom: status bar, nav bar, profile content. Confirms the placement fact. |
| status bar | visible. "9:41" on the left. Cellular bars (4), Wi‑Fi and a full black battery on the right. No carrier name or other icons. Light-mode (black) glyphs on the light grey nav background. |
| theme | light (day). Grouped grey background, white inset card. |
| seam (first vs last) | 0.207574 |
| loop clean | yes |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 3.500 s |
| frame count | 210 (0–209) |
| fps | 60 |
| region | TOP of the screen. The frame starts directly with the blue collapsed profile action bar, then content. Confirms the top placement. |
| status bar | NOT visible. The top 0–150 px is a flat blue (≈ #5A8FBB) action bar band. A 2× zoom of y 0–60 shows no icons and no time, so the status bar was cropped or hidden in the original. |
| theme | light (default blue Telegram Android theme) |
| seam (first vs last) | 0.123013 |
| loop clean | yes |

## 3. Timeline

Motion values come from motion.csv. motion.csv has 209 lines; line i (0-based, pts (i+1)/60) is the difference between frame i and frame i+1, i.e. the change that first becomes visible in frame **i+1** (re-checked with ffmpeg tblend). Motion values below are quoted by line index; "first changed frame" = line + 1. Frame numbers in the event column are the frames where the change is visible.

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 4 | 5 f / 0.083 s | Static hold, collapsed state. The business-hours row shows "Open" / "closes in 2 hours" with a down-chevron. | no | nothing |
| 2 | 5 | 0.083 | 29 | 25 f / 0.417 s | Tap indicator appears (motion 0.01–0.31). It starts as a small faint light-blue ring on the chevron (f6, Ø ≈ 80 px), grows into a large, very faint thick ring (f18–24, Ø ≈ 210 px, centred roughly on or slightly up-left of the chevron at ≈ (630,475)), then contracts onto the chevron (f30, Ø ≈ 115 px, more opaque, centred ≈ (652,507)). | yes. Ring on the down-chevron at the right end of the business-hours row (target ≈ x 652, y 507). | tap ring only (scale + opacity) |
| 3 | 30 | 0.500 | 59 | 30 f / 0.500 s | Touch-down at f30: the ring is at its tightest (thick ring, hole ≈ 50 px) over the chevron; the layout first moves in f31 (motion line 29 = 0.05 → line 30 = 2.10). The row expands. The card grows by about 391 px (hours/location separator y 542 → 933; location label y ≈ 575 → ≈ 966). Six day rows appear between the status line and the location row. They slide down from under the status line, so the bottom rows (Sunday, Monday) show first (f36) and Wednesday arrives last (f48). The chevron rotates 180° (v → ^), with intermediate angles visible at f36 and f42. Location row, tab strip and posts grid are pushed down, and the tab strip and grid leave the frame by about f42. After the touch-down the ring widens slightly outwards (outer Ø ≈ 115 → ≈ 150 px) while fading (faint at f40–44, gone by f48). Ease-out: peak motion line 35 (15.1, change visible in f36), long tail; last change visible in f60 (line 59 = 0.14), static from f60. | yes (fading ring from beat 2) | card height, 6 hour rows (slide + clip), chevron rotation, location row, separators, tab strip, posts grid, tap ring fade |
| 4 | 60 | 1.000 | 148 | 89 f / 1.483 s | Static hold, expanded. f119 shows 0.01 (encoder noise, nothing visible). f149 is still identical to f148. | no | nothing |
| 5 | 149 | 2.483 | 179 | 31 f / 0.517 s | Collapse with **no tap indicator**. The command happens at f149; the first changed frame is f150 (motion line 149 = 1.17). The chevron rotates back (still ^ at f150 → about 90°, "<", at f156 → v by f168). The rows slide up under the status line, top rows first: at f156 Friday's second range, Saturday, Sunday and Monday remain, and at f168 only a sliver of Monday remains. The card shrinks back. Location, tab strip and posts grid move up and are back in place at f180 (line 179 = 0.07 is the last visible change, static from f180). Peak motion line 158 (12.5, visible in f159). | no | card height, hour rows, chevron, location row, tab strip, posts grid |
| 6 | 180 | 3.000 | 209 | 30 f / 0.500 s | Static hold, collapsed. This is the same as frame 0 and wraps into frame 0. | no | nothing |

### Android
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 4 | 5 f / 0.083 s | Static hold, collapsed. The row shows "Open" (green), "Business hours" and "closes in 2 hours" with a down-chevron. | no | nothing |
| 2 | 5 | 0.083 | 29 | 25 f / 0.417 s | Same tap-indicator animation as iOS (motion 0.01–0.29): a small faint ring at f6, large faint ring at f18–24 (Ø ≈ 210 px), contracting onto the chevron at f30 (Ø ≈ 115 px, centred ≈ (668,513)). | yes. Ring on the down-chevron right of "closes in 2 hours" (≈ x 668, y 513). | tap ring only |
| 3 | 30 | 0.500 | 59 | 30 f / 0.500 s | Touch-down at f30 (tightest ring); the layout first moves in f31 (line 30 = 1.89). The row expands, and the area grows by about 396 px (hours/location divider y 547 → 942; address line y ≈ 585 → ≈ 981). The difference from iOS: the rows are **revealed top-down** by a growing clip. Wednesday and Thursday show first (f36), and Monday is reached around f48. The chevron rotates 180° (v → ^). Location row, grey section gap, tab strip and grid are pushed down, and the tab strip leaves the frame by about f42. The ring widens slightly while fading (faint at f40–44, gone by about f48). Peak motion line 35 (13.9, visible in f36); static from f60. | yes (fading ring) | container height (clip), hour rows, chevron, location row, divider, section gap, tab strip, grid, ring |
| 4 | 60 | 1.000 | 148 | 89 f / 1.483 s | Static hold, expanded (f119 shows 0.01 of noise). | no | nothing |
| 5 | 149 | 2.483 | 180 | 32 f / 0.533 s | Collapse with **no tap indicator**. First changed frame f150 (line 149 = 0.44). The chevron rotates back (still ^ at f150 → about 90°, "<", at f156 → v by f168). The clip shrinks from the bottom: Wednesday, Thursday and Friday remain at f156, and only a sliver of **Wednesday** (top of "Wednesday … 09:00 - 18:00") remains at f168. Location, tab strip and grid move up. The start is slower than iOS (lines 149–154 at 0.4–4.1, peak line 159 = 10.3, visible in f160); last visible change f181 (line 180 = 0.01, noise level). | no | container height, hour rows, chevron, location row, section gap, tab strip, grid |
| 6 | 181 | 3.017 | 209 | 29 f / 0.483 s | Static hold, collapsed. This is the same as frame 0. | no | nothing |

## 4. Screens & UI

One screen on both platforms: **another user's profile** (the business account "Sweet Bakery"), scrolled so that the avatar header has collapsed into the compact navigation bar. The screen order is: profile (collapsed hours) → profile (expanded hours) → profile (collapsed hours). There are no menus, sheets or keyboard.

iOS layout, top to bottom: status bar → nav bar ("< Back", centred title with emoji status, subtitle) → grey grouped background → white rounded inset card containing the bio row, business-hours row and location row (with a map thumbnail on the right) → shared-media tab strip (blue selected tab, underline) → 3-column photo grid.

Android layout, top to bottom: blue action bar (back arrow, round avatar, title with emoji status, subtitle, ⋮ menu) → white section with a blue "Info" header containing bio + "Description", hours row (green "Open" over "Business hours"), divider, location row (address, "Location", map thumbnail) → grey gap → tab strip → 3-column grid.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (status bar) | status bar left | iOS |
| Back | ui | nav bar left, blue, with < chevron | iOS |
| Sweet Bakery | content (name) | nav/action bar title, followed by emoji status | iOS + Android |
| last seen just now | ui (presence) | under title (grey on iOS, light blue-white on Android) | iOS + Android |
| bio | ui (label) | card row 1 label (lowercase, small) | iOS |
| Info | ui (section header) | blue header above the bio | Android |
| Sweet Bakery offers an exquisite selection of handmade cakes, pastries, and breads, crafted using traditional recipes and the finest ingredients. | content (bio) | bio value, wrapped as "…selection / of handmade cakes, pastries, and breads, / crafted using traditional recipes and the / finest ingredients." | iOS + Android (same wrap) |
| Description | ui (label under bio) | grey caption under the bio | Android |
| business hours | ui (label) | hours row label above status | iOS |
| Open | ui (status, green) | hours row, left | iOS + Android |
| Business hours | ui (caption) | under "Open" | Android |
| closes in 2 hours | ui (status detail, grey) | hours row, right, before the chevron | iOS + Android |
| Wednesday | ui (weekday) | expanded row 1 | iOS + Android |
| 9:00 - 18:00 | content-derived (formatted time) | Wednesday value | iOS |
| 09:00 - 18:00 | content-derived | Wednesday value | Android |
| Thursday | ui | expanded row 2 | both |
| open 24 hours | ui | Thursday value | both |
| Friday | ui | expanded row 3 (two-line value) | both |
| 9:00 - 18:00 / 14:00 - 18:00 | content-derived | Friday value, two lines | iOS |
| 09:00 - 14:00 / 16:00 - 20:00 | content-derived | Friday value, two lines | Android |
| Saturday | ui | row 4 | both |
| closed | ui | Saturday value | both |
| Sunday | ui | row 5 | both |
| closed | ui | Sunday value | both |
| Monday | ui | row 6 | both |
| 9:00 - 18:00 | content-derived | Monday value | iOS |
| 09:00 - 18:00 | content-derived | Monday value | Android |
| location | ui (label) | location row label | iOS |
| Bakery Island, Sweet Street, / Dubai, UAE | content (address) | location value, two lines | both |
| Location | ui (caption) | under the address | Android |
| Posts | ui (tab, selected, blue) | tab strip 1 | both |
| Media | ui (tab) | tab 2 | both |
| Files | ui (tab) | tab 3 | both |
| Voice | ui (tab) | iOS tab 4, Android tab 5 | both |
| Links | ui (tab) | iOS tab 5, Android tab 4 | both |
| GIFs | ui (tab) | tab 6 (fully visible, ends ≈ 30 px from the right edge) | iOS |
| M… | ui (tab, cut off at the right edge) | tab 6. Only "M" is visible; it is probably "Music" (cannot be confirmed from the frames). | Android |

Non-text UI: iOS down-chevron (disclosure arrow, grey, rotates 180°); Android down-chevron (thin, grey); iOS separators between card rows (inset); Android divider above the location row; ⋮ overflow icon (Android); ← back arrow (Android); the selected-tab underline (blue pill, both).

Note: on iOS there is no visible "bold" or highlight on today's row (Wednesday). On Android the weekday names look regular weight, and no highlight can be confirmed.

## 5. Assets

| type | description | animated? | where used | platform | origin |
|---|---|---|---|---|---|
| avatar | Round avatar: a slice of vanilla/cream layer cake with a red strawberry on top, on a flat pink/magenta background (≈ #FF80F0). It matches the emoji-status art, so it is probably an avatar-constructor (emoji + background) photo, but this cannot be confirmed. | no | action bar, left of the title | Android (iOS avatar is scrolled away, not visible) | custom content (avatar photo); the art may come from a Telegram emoji pack |
| custom_emoji (emoji status) | Cake slice with a strawberry, the same art as the avatar, shown right of the name | no visible animation during the clip | title on both platforms | iOS + Android | Telegram custom emoji (emoji status, which requires the bakery account to be Premium). The pack/document is unknown. It is not the Apple 🍰 glyph, because both platforms show identical art. |
| photo | Post 1: tall white cake with an abundant pastel flower crown (roses, small blossoms, greenery) and gold dots | no | Posts grid, column 1 | both | custom content (AI-style product photo) |
| photo | Post 2: modern geometric white/grey ombré cake with cut-out panels and a dark-brown/white sugar-flower and feather topper | no | Posts grid, column 2 | both | custom content |
| photo | Post 3: drip cake with a rainbow-layered slice cut out, a white lace-textured top and pastel flowers | no | Posts grid, column 3 | both | custom content |
| photo (map) | Map thumbnail. iOS: light Apple-Maps style snapshot with a blue round location pin with a white stem. Android: light map tile with a red Google-style pin and blue (water) corners. | no | location row, right | iOS / Android (different) | rendered by the app from the business location coordinates (a network map snapshot; must be seeded or cached offline) |
| icon | Disclosure chevron (iOS `Item List/DownArrow`, Android arrow) | rotation | hours row | both | Telegram bundled |
| icon | Back chevron + "Back" (iOS); ← arrow and ⋮ (Android) | no | nav bar | both | Telegram bundled |
| icon | Status bar cellular, Wi‑Fi, battery | no | status bar | iOS | system |
| other (tap indicator) | Light-blue (≈ #BFDDF7 at partial opacity) thick ring: grow-then-contract approach (tightest at f30, hole ≈ 50 px), then widens slightly (≈ 115 → 150 px) while fading out by f48 | yes | over the chevron, f5–≈f45 | both | added by the original editor (post-production overlay) |
| other (posts behind) | Only the top row of 3 posts is visible and cropped. Whether more posts exist below is unknown. Recommend seeding at least 3, ideally 6. | — | grid | both | custom |

No stickers, animated emoji, video or wallpaper appear.

## 6. Loop

- The seam is 0.2076 on iOS and 0.1230 on Android (both ≤ 0.5), so the loop is clean. First and last frames are the same collapsed state. The only differences are encoder noise.
- The loop works because the scenario returns to its start: collapsed → expand (tap) → hold → collapse → collapsed hold. Frames 180–209 equal frames 0–4, and frames 5–29 differ only by the tap ring.
- For the remake: the end state must equal the start state exactly. That means the hours row is collapsed, the chevron points down, the scroll offset is identical (bio card at the same y under the nav bar), and the presence ("last seen just now"), status bar time, tab selection and grid images do not change. Pin the status bar clock (9:41 or whatever is chosen) so it cannot tick, and make sure no presence or "closes in N" text recomputes mid-take. The collapse must restore layout to the pixel (no residual scroll). End with ≥ 0.25 s of static collapsed hold and start with ≥ 0.08 s of static hold before the indicator appears. The tap ring must have fully faded before the expanded hold, and the collapse tap's ring (if added, see §9) must have fully faded before frame 180.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| status bar | visible (9:41, signal, Wi‑Fi, battery) | not visible (cropped / flat blue) |
| header | light nav bar, "< Back", centred title + subtitle, no avatar | blue action bar, ← back, round avatar, left-aligned title + subtitle, ⋮ |
| info block | white rounded inset card on grey; labels ABOVE values ("bio", "business hours", "location", lowercase) | flat white section with a blue "Info" header; captions BELOW values ("Description", "Business hours", "Location") |
| hours row | "business hours" label, then "Open" + "closes in 2 hours" on one line | "Open" (larger green) above the "Business hours" caption; "closes in 2 hours" right-aligned |
| Friday hours | 9:00 - 18:00 and 14:00 - 18:00 (overlapping ranges) | 09:00 - 14:00 and 16:00 - 20:00 |
| time format | 9:00 (no leading zero) | 09:00 (leading zero) |
| expand animation | rows slide down from under the status line (bottom rows first); card grows ≈ 391 px | top-down clip reveal (Wednesday first); grows ≈ 396 px |
| collapse animation | rows slide up (top rows disappear first); first change f150, static from f180 | bottom-up clip shrink (Wednesday is the last row visible); first change f150, static from f180/181, softer start |
| tabs | Posts, Media, Files, Voice, Links, GIFs | Posts, Media, Files, Links, Voice, M… (Music?) |
| map thumb | blue round pin, Apple-style map | red Google-style pin |
| timing | identical: tap f5–30, expand f30–59, hold f60–148, collapse f149–179/180 | same |
| length | 210 f | 210 f |

## 8. Old-design elements

- **"closes in 2 hours" no longer exists** in either current client. Current iOS (`PeerInfoScreenBusinessHoursItem.swift`) shows today's hours text (e.g. "9:00 - 18:00") on the right when open, and "Opens in N hours/minutes", "Opens today at…" and similar only when closed. Current Android strings also have only `BusinessHoursProfileOpensIn*`, with no "closes in". The remake will show today's hours in that place unless the scenario changes to a closed state.
- iOS nav bar: classic text "< Back" button and a plain title. The current iOS 26-era design uses glass-style circular nav buttons and a different compact profile header. The exact look is unknown until rendered.
- iOS card/tab strip: the inset card and the underlined text tab strip ("Posts…GIFs") may now be a glass/pill segmented control. Unknown.
- iOS status bar: the layout is that of a notched / Dynamic Island iPhone (bold "9:41" centred in the left ear at x ≈ 130, y ≈ 52; signal/Wi‑Fi/battery centred in the right ear; status bar ≈ 95 px ≈ 52–54 pt at the 720 px / ~393 pt scale). The island itself is not drawn. The new output needs the standard status bar of the chosen 402 pt device (iPhone 17/18 Pro class).
- Android: the solid blue (#5A8FBB) collapsed action bar with avatar is the old profile header. The current Android profile header may be different (colour and layout), so verify on the beta build. "Description" under the bio of a **user** looks like an old label (current strings use "Bio" (`UserBio`) for users). Unknown which label the current build shows for a business user.
- Android tab order (Links before Voice) and the tab text style may differ.
- Map snapshot style and pin icons may differ in current builds.
- Fonts: SF Pro (iOS) and Roboto (Android). These are probably unchanged, but sizes and paddings differ (iOS card row height, Android 2× caption sizes).
- The tap indicator (light-blue ring) is a post-production overlay, not part of the app. The new pipeline must recreate it consistently.

## 9. Demo-mode requirements

Seed offline:
- The viewer's own account (any; Premium status is not needed to view business hours).
- Peer user "Sweet Bakery" (a business account):
  - Premium/business flags so the emoji status renders.
  - Emoji status = the cake-slice custom emoji (the document must be cached).
  - Avatar photo (cake on pink).
  - Presence "last seen just now" (online-recently with a frozen timestamp).
  - Bio text.
  - `businessWorkHours`: timezone = the device timezone, to avoid the "my time / local time" switch. Schedule: Wed 9–18, Thu 0–24, Fri two ranges (iOS 9–18 and 14–18; Android 9–14 and 16–20; unify for the remake), Sat and Sun closed, Mon 9–18. Tuesday is not visible in the clip because the list shows 6 days starting from today. Verify whether the current apps list 7 days; if they do, Tuesday's value must also be specified.
  - `businessLocation`: address "Bakery Island, Sweet Street, Dubai, UAE" + geo point, with an offline map-snapshot image.
  - Pinned stories ("Posts" tab) with ≥ 3 cake photos, thumbnails cached.
  - Shared-media tab availability so the tab strip shows the same tabs (Media, Files, Voice, Links, GIFs / Music). Tabs appear only if the media exists, so seed at least one of each or accept fewer tabs.
- Device clock frozen to a **Wednesday** inside open hours, e.g. 9:41 status bar. With the original "closes in 2 hours" this would have meant 16:00 local; the current clients won't show it anyway.
- Profile opened and pre-scrolled so the bio card sits just below the nav bar (avatar header fully collapsed), identical at start and end.

Must work without network: profile load from cache, avatar/emoji status/story thumbnails/map snapshot from local files, presence not refreshing, no "connecting…" or "updating…" in the title.

Scripted interactions (60 fps timeline, frames in source indices):
1. f0–4: static.
2. f5–29: tap-indicator approach on the hours row chevron (or the whole row), with the touch-down at **f30**.
3. f30: programmatic tap → expand (≈ 30 frames animation; let the app's own animation run).
4. f60–148: hold.
5. **f149**: second tap → collapse. The original shows no indicator. Because the requirements ask for taps to be shown, add an identical indicator approaching from ≈ f124 so the press lands at f149, with the ring fading by ≈ f170.
6. f180–209: hold collapsed.

If the app's expand or collapse animation is not exactly 30 frames, keep the touch-downs at f30 and f149 and absorb the difference in the holds.

## 10. Localization

UI strings (from the language pack):
- iOS:
  - `Common.Back` "Back"
  - `LastSeen.JustNow` "last seen just now"
  - `Profile.About` "bio"
  - `PeerInfo.BusinessHours.Label` "business hours"
  - `PeerInfo.BusinessHours.StatusOpen` "Open"
  - "closes in 2 hours" (old; no current key; current shows today's hours)
  - `Weekday.Wednesday/Thursday/Friday/Saturday/Sunday/Monday`
  - `PeerInfo.BusinessHours.DayOpen24h` "open 24 hours"
  - `PeerInfo.BusinessHours.DayClosed` "closed"
  - `PeerInfo.Location.Label` "location"
  - Tabs: "Posts" (key to verify in the current build), `PeerInfo.PaneMedia` "Media", `PeerInfo.PaneFiles` "Files", `PeerInfo.PaneVoiceAndVideo` "Voice", `PeerInfo.PaneLinks` "Links", `PeerInfo.PaneGifs` "GIFs"
  - Possibly `PeerInfo.BusinessHours.TimezoneSwitchMy/Business` if the timezones differ (avoid this)
- Android:
  - "last seen just now"
  - `Info` "Info"
  - "Description" (`DescriptionPlaceholder`?) or `UserBio` "Bio"
  - `BusinessHoursProfileNowOpen` "Open"
  - `BusinessHoursProfile` "Business hours"
  - weekday names (system/LocaleController)
  - `BusinessHoursProfileOpen` "open 24 hours"
  - `BusinessHoursProfileClose` "closed"
  - `BusinessProfileLocation` "Location"
  - `ProfileStories` "Posts"
  - Media/Files/Links/Voice tabs, `SharedMusicTab2` "Music"
- Time ranges are formatted by locale (12/24 h, leading zero, separators). Weekday order starts at "today".

Content strings (per-language profile data):
- Name "Sweet Bakery"
- Bio (one sentence, 4 lines in English)
- Address "Bakery Island, Sweet Street, Dubai, UAE"

Length/timing notes:
- The bio wraps to 4 lines in EN. Longer translations (de, ru, uk, it) may wrap to 5 lines and push the hours row down. That is fine because the scene is static, but the tap target y must be read per language.
- Long weekday names or time formats (e.g. "9:00 AM – 6:00 PM") may wrap the Friday two-range value.
- The status text on the right (today's hours or "Opens in…") can collide with "Open" in long languages.
- Tab names can push "GIFs"/"Music" further off-screen.
- RTL languages (ar, fa, he) mirror the row, so the chevron and the tap target move to the left.

## 11. Verification

Independent check against the frames, motion.csv, ffprobe and the source MP4s (both platforms).

What was checked:
- **ffprobe**: both files 720 × 1070, 60/1 fps, 3.500 s, 210 frames (counted). Matches §2.
- **seam.txt**: iOS 0.207574, Android 0.123013. Matches. first.png/last.png and f180–f204 equal f0 visually on both. Loop is clean.
- **Motion onsets** (value > 0.3 after ≥ 10 lines ≤ 0.3): iOS lines 23 (0.31, the tap ring at its largest, brushing the threshold; explained by row 2) and 149 (1.17, collapse; row 5). Android lines 30 (1.89, expand; row 3) and 149 (0.44, collapse; row 5). Every onset is explained within ±6 frames; every row with motion has motion. No unexplained onsets.
- **Strings**: compared verbatim on iOS f0, f36, f48, f90, f156, f168, f192 and Android f0, f36, f90, f156, f168, f192 (native frames and contact sheets): name, presence, bio (same 4-line wrap), labels/captions, "Open", "closes in 2 hours", all six weekday rows and values (iOS 9:00 - 18:00 / open 24 hours / 9:00 - 18:00 + 14:00 - 18:00 / closed / closed / 9:00 - 18:00; Android 09:00 - 18:00 / open 24 hours / 09:00 - 14:00 + 16:00 - 20:00 / closed / closed / 09:00 - 18:00), address, tab names and order. All correct.
- **Region / status bar / theme**: iOS top region with status bar, light; Android top region, no status bar (flat blue 150 px action bar), light. Correct.
- **Assets**: avatar (Android), cake emoji status (both), 3 post photos, map thumbnails (blue Apple-style pin / red Google-style pin with blue water corners), chevrons, nav icons, tap ring. No omitted asset found (no stickers, wallpaper, video or extra emoji).
- **iOS vs Android differences**: header, info layout, Friday hours, time format, tab order, map pin, expand direction (iOS bottom rows first, Android top-down) all confirmed on frames.

What was wrong and corrected:
1. Motion-index convention: the storyboard treated motion.csv line i as frame i. Line i is actually the change between frames i and i+1 (visible in frame i+1). The touch-down/command frames (f30, f149) stay, but the first changed frames are f31 and f150; peaks are visible in f36 / f159 (iOS) and f36 / f160 (Android); the expanded state is static from f60 and the collapsed end state from f180 (Android f180/181). Timeline rows annotated accordingly.
2. Expansion size: iOS card grows ≈ 391 px (separator y 542 → 933), not ≈ 352 px (the old text already contradicted itself with 575 → 967). Android grows ≈ 396 px (divider y 547 → 942), not ≈ 410 px. Fixed in §3 and §7.
3. Collapse chevron timing: at f150 the chevron is still pointing up on both platforms (not "<"); it is at ≈ 90° ("<") at f156 and down by f168. Fixed in both timelines.
4. Android collapse at f168: the remaining sliver is **Wednesday** (top row), not Thursday, which is consistent with the bottom-up clip shrink. Fixed.
5. Tap ring after touch-down: it does not just fade; it widens slightly (≈ 115 → 150 px outer) while fading, gone by f48. Its tightest state is at f30. Fixed in §3 and §5.
6. iOS "GIFs" tab is fully visible, not clipped. Fixed in §4.
7. §8 claimed the iOS status bar is an older-iPhone (no Dynamic Island) layout. The time and icon placement are those of a notched / Dynamic Island iPhone. Fixed.

Not changed (verified correct): scenario, strings table, hold lengths, loop analysis, demo-mode requirements, localization notes.

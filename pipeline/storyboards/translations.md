# Storyboard — "translations" (Telegram Premium: Real-Time Translation of whole chats)

Sources: `premium_promo_videos/ios/translations.mp4` and `premium_promo_videos/android/translations.mp4`. Frame numbers are SOURCE frame indices at 60 fps. motion.csv line N is the difference between frame N and frame N-1. The two clips come from **the same post-production edit**. Their motion curves match frame for frame (the differences are at most ±2 frames), so the timeline below applies to both. Android-only details are marked.

Placement fact **confirmed**: the clip shows the **TOP** of the phone screen: status bar, then the navigation bar, then the translate bar, then the chat content. Theme: **light** throughout. Both apps' paywall code confirms it. iOS `PremiumLimitsListScreen.swift` / `PremiumDemoScreen.swift` use `PhoneDemoComponent(position: .top, model: .island, videoFile: videos["translations"], decoration: .hello)`, and the title is `Premium_Translation`.

---

## 1. Summary

The clip demonstrates **translating entire chats with one tap**, a Premium feature, through the translate bar under the chat header. It opens in a Ukrainian channel, «Чим займемось?», which is scrolling down through long event posts. The user taps **"Translate to English"**. Every post dissolves into a noisy blur and comes back in English, and the bar now reads **"Show Original"**. The list keeps scrolling and then scrolls back to the top. An in-app notification arrives from a Chinese group, «旅行讨论：中国». Tapping it opens the group, where the user taps "Translate to English" again and the Chinese conversation turns into English. Next the user opens the translate bar's **"…" menu**, picks **"Choose Another Language"**, and selects **Arabic**. The same messages, including the reply quote, re-render in right-to-left Arabic. The clip ends with a back (pop) transition into the channel in its untranslated starting state, which closes the loop. The viewer should notice three things: a whole chat translates at once, including bold and italic text, links and reply quotes; it works for any source language (Ukrainian, Chinese); and any target language can be chosen.

## 2. Format

| Property | iOS | Android |
|---|---|---|
| Pixel size | 1178 × 1752 | 720 × 1074 |
| Implied logical size | ≈393 pt × 584 pt at 3× (iPhone 14/15 Pro width) | 360 dp × 537 dp at 2× |
| Duration | 9.000 s | 9.000 s |
| Frame count | 540 (0–539) | 540 (0–539) |
| fps | 60 | 60 |
| Region | top (status bar + nav bar + translate bar + content) | top (status-bar area + action bar + translate bar + content) |
| Status bar visible | **Yes**. Black glyphs on the light nav-bar background (dark-content style). Left: **9:41**. Right: cellular (4 bars), Wi-Fi, full battery. No notch or island drawn. Fixed on every frame, including the push and pop. | **Status-bar area visible but empty**: a ≈78 px (≈39 dp) band in the action-bar blue with **no icons and no clock** (removed in post). The action bar starts below it. |
| Theme | light; default iOS "Day" colours (blue accent #007AFF-like) | light; classic Telegram Android blue action bar (≈#517DA2) |
| Seam value (first vs last, mean abs diff 0–255) | **3.43864** | **2.95971** |
| Loop clean | **No** (seam > 0.5). Visually near-continuous. See §6. | **No** (seam > 0.5). Visually near-continuous. |

Target for the remake: output 780 × 1170 at 60 fps, with the screen **402 pt (iOS) / 402 dp (Android) wide**. That is 1.9403 px per pt, so the visible height is ≈603 pt. The old clips show ≈584 pt at a 393 pt width (aspect 0.672, against 0.667 for the target), so the remake shows about 19 pt more content at the bottom. A standard status bar is required, because this is the top of the screen.

## 3. Timeline

### iOS (Android is identical in frames; Android tap coordinates are listed in §7)

The tap indicator is a post-production, translucent **light-blue ring** (stroke ≈90 px on iOS, outer diameter up to ≈470 px ≈ 157 pt). It appears small and faint, grows for ≈10 frames, then contracts towards the press point as the action fires, and fades out. Positions are iOS pixel coordinates (1178-wide frame).

| # | start frame | time (s) | end frame | duration (frames) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 1 | 1 | Loop point. The channel «Чим займемось?» is untranslated (Ukrainian). The bar reads "Translate to English". The top of the post "📆 Події на тиждень 15 - 21 травня." sits right under the translate bar (bubble top ≈ y 460). | no | — (still settling from the end-of-clip pop; frame 539→0 is continuous) |
| 2 | 1 | 0.017 | 165 | 164 | **One long scripted scroll down** through the channel. It eases in (motion 0.7→39 by f62), peaks around f60–64, then decelerates slowly and stops at f165. The content travels from the top of the Events post, through its Ukrainian paragraphs and the Taco Bull post, to the bookstore post. The translation in rows 3–4 happens **during** this scroll and the scroll is not interrupted. | no (scroll has no indicator) | message list (vertical offset) |
| 3 | 72 | 1.200 | 100 | 28 | **Tap 1 on "Translate to English"** in the translate bar. The ring appears at f72, grows to f82, contracts f84–96 and fades by ≈f100. | **yes**: ring centred ≈(590,375) on the "Translate to English" label | ring |
| 4 | 92 | 1.533 | 124 | 32 | **Channel translation.** The bar label cross-fades "Translate to English" → "Show Original" (f94–98) and the translate icon redraws. All visible bubbles turn into a noisy, smeared blur (f92–116) while their sizes relayout to the English text length. English text resolves from blur to sharp (f116–124). The 4-colour gradient wallpaper visibly shifts during this phase. | (ring from row 3 is still fading) | bar label + icon, bubble contents (blur/dissolve), bubble heights/widths, wallpaper gradient, list offset (still scrolling) |
| 5 | 124 | 2.067 | 165 | 41 | The scroll keeps decelerating over the English posts: the end of "Is it true that Taco Bull…", then "😳 The legendary bookstore Page is opening a second store." It settles with the bookstore post filling the screen; f165 is static (motion 0.20). | no | message list |
| 6 | 166 | 2.767 | 211 | 45 | **Fast scroll back up** with ease-in-out (peak f179–191). It passes "May 19th, Friday…" and the screening paragraph and ends with "📆 Events for the week of 15 - 21 of May" at **the same offset as frame 0**. | no | message list |
| 7 | 199 | 3.317 | 206 | 7 | **In-app notification banner** drops in from the top, with a slight settle at f203–206. It is a white rounded card under the status bar, overlapping the nav bar. Contents: avatar (a woman's photo), title "旅行讨论：中国", preview "赵艺萌: 我会推荐北京：北京是一个高楼耸立" (truncated), "now". | no | banner (y-translate) |
| 8 | 206 | 3.433 | 240 | 34 | Static hold: the channel, translated and at the top, with the banner shown. The calendar emoji animates (page flip). | **yes**: ring on the banner, ≈(580,240), visible f220–247 (grows f220–232, contracts f234–247) | ring, 📆 animated emoji |
| 9 | 241 | 4.017 | 270 | 29 | The banner slides up and out (f241–245). **Push transition** into the group «旅行讨论：中国»: the new screen slides in from the right, and the channel moves left with parallax and dims (grey overlay). The nav titles cross-move and the Back button stays. Settles ≈f266–270. The group opens **untranslated (Chinese)**, with the bar reading "Translate to English". | (ring from row 8 still contracting until ≈f247) | banner, both screens (x), dim overlay, nav bar items |
| 10 | 270 | 4.500 | 301 | 31 | Hold in the group chat. The large sticker (heart-lantern character with floating hearts) animates continuously (motion ≈1.3–2.8). | no | sticker |
| 11 | 282 | 4.700 | 306 | 24 | **Tap 2 on "Translate to English"** in the group. The ring grows f282–290 and contracts f292–302. | **yes**: ring ≈(590,375) on the label | ring |
| 12 | 302 | 5.033 | 330 | 28 | **Group translation → English.** The label cross-fades to "Show Original" (f302–308). Both message bubbles blur and dissolve (f302–324) and relayout (Melissa's bubble grows to 4 lines). English resolves at f324–330. The reply quote changes too ("我一直想去中国" → "I've always wanted to go to China..."). The wallpaper gradient shifts. | no | bar label/icon, bubble text, bubble sizes, wallpaper gradient, sticker |
| 13 | 330 | 5.500 | 362 | 32 | Hold, English shown. | **yes**: ring on the **"…" (more) button** at the right end of the translate bar, ≈(1080,375), visible f346–364 (grows f346–354, contracts f356–362; partly off the right edge) | ring, sticker |
| 14 | 363 | 6.050 | 372 | 9 | **Translate options menu** appears, anchored under the "…" button at top right. It scales and fades in, and the chat behind is **not** blurred. Items: "Choose Another Language" (translate icon), "Do Not Translate Chinese" (hand icon), "Hide" (⊗ icon). Icons are on the right. | no | menu (scale + alpha) |
| 15 | 372 | 6.200 | 405 | 33 | Menu hold. | **yes**: ring on "Choose Another Language", ≈(810,530), visible f388–406 (grows f390–398, contracts f400–406) | ring, sticker |
| 16 | 406 | 6.767 | 420 | 14 | The menu **pushes to the language list** inside the same popup. The new page slides in from the right and the popup grows taller. List: "← Back", a separator, "English ✓", "Arabic", "Chinese", "French", "German", "Italian", "Japanese" (cut off at the bottom). Settled by f420. | no | menu pages (x), menu height |
| 17 | 420 | 7.000 | 451 | 31 | Hold on the language list. | **yes**: ring on "Arabic", ≈(750,810), visible f428–452 (grows f430–440, contracts f442–452) | ring, sticker |
| 18 | 451 | 7.517 | 480 | 29 | Arabic is selected: the menu fades out (f452–462), the bubbles blur and dissolve (f452–476) and re-render **right-to-left in Arabic**, including the reply quote. The bubbles shrink and relayout (f474–480). The label stays "Show Original". | no | menu alpha, bubble text/sizes, wallpaper gradient, sticker |
| 19 | 480 | 8.000 | 510 | 30 | Hold, Arabic shown. | no | sticker |
| 20 | 511 | 8.517 | 539 | 28 | **Pop transition back** to the channel, with **no tap or back-swipe indicator**. The group slides out to the right with a shadow, and the channel slides in from the left (parallax), un-dimming. The channel is back in its **untranslated Ukrainian** state ("Translate to English") at the frame-0 offset. The motion decays (9.3 → 1.9) into frame 0 of the loop. | no | both screens (x), dim overlay, nav bar items |

Static holds are rows 8, 10, 13, 15, 17 and 19. The clip is never fully still for 10 frames in a row: the quietest stretch is f212–240 (motion 0.15–0.75, only the 📆 emoji and the banner tap ring move), plus the single frame f165. In the group chat the sticker never stops animating (motion ≈0.8–2.0 floor). Note: the isolated 1–3-unit spikes every 12 frames in motion.csv (iOS f219, 231, 279, 291 …; Android f223, 235, 282, 294 …) are I-frames of the GOP-12 encode (checked with ffprobe pict_type), not motion.

## 4. Screens & UI

Screens in order: (A) the channel «Чим займемось?», untranslated → (A') the same channel translated to English (with the in-app banner over it) → (B) the group «旅行讨论：中国» in Chinese → (B') group in English → translate menu → language list → (B'') group in Arabic → (A) the channel, untranslated again.

UI elements:
- **iOS nav bar**: "‹ Back" (chevron and text, no unread counter); a centred two-line title (bold title plus a grey subtitle); a round peer avatar on the right. The bar is translucent light grey.
- **iOS translate bar** (under the nav bar, same background): a centred translate icon (A/文 glyph) with a blue label; a "…" in a blue outlined circle at the right.
- **Android action bar**: blue, with ← back, a round avatar, a bold white title, a lighter subtitle and ⋮ on the right.
- **Android translate bar**: white strip with a centred icon and a blue label; the right icon is a "sliders" glyph (`msg_mini_customize`).
- **Channel posts**: white bubbles without author names, with a reaction row (💛 count, 💙 count) and a footer of eye icon + views + time.
- **Group messages**: bubbles with a coloured sender name, an avatar at the bottom-left of each group, a reply quote (vertical bar + name + text) and time "9:41".
- **In-app banner**, translate options menu and language list, as described in §3.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome (status bar) | status bar, left | iOS |
| Back | ui | nav bar back button (both chats) | iOS |
| Чим займемось? | content (channel title) | nav/action bar title, screen A | both |
| 439 093 subscribers | ui (count is content; format `%@ subscribers`) | nav/action bar subtitle, screen A | both |
| Translate to English | ui | translate bar, screens A and B (before tap) | both |
| Show Original | ui | translate bar after translating | both |
| 📆 Події на тиждень 15 - 21 травня. | content (bold; 📆 is animated custom emoji) | post 1 title | both |
| 15 травня, понеділок | content (italic) | post 1 | both |
| Відкриття нової виставки у **The Clothed Room**. Нові архівні картини Олега Голосія та ретроспектива творчості митця. У день відкриття - лекція від кураторки Дарини Перстненко. | content | post 1 | both |
| 17 травня, середа | content (italic) | post 1 | both |
| Концерт гурту **Днівне Навчання** в новому клубі **Батіг і Пиріг**. В програмі всі старі хіти і новий альбом, який вийде онлайн лише через місяць. Квитки вже майже закінчились, всім зацікавленим рекомендуємо поквапитись. | content | post 1 | both |
| Показ фільму **Ліхтенштейн, Ліхтенштейн** у кінотеатрі **Березень** за участі режисера Григорія Лубіча. Перед показом буде коротка Q&A сесія та анонс нового проекту режисера. Квитки за [посиланням]. | content ("посиланням" is a link) | post 1 | both |
| 19 травня, п'ятниця | content (italic) | post 1 | both |
| Відкриття нового ресторану **Це Для Гостів** на вул. Вейтарська, 21. Новий проєкт від авторів закладу **Столик на Двох** працював у тестовому режимі, але тепер відкривається для всіх. У меню - перепілка з буряковим пюре, різотто з печерицями та еклери з лавандовим кремом. Ресторан описують як "висока кухня по доступним цінам". | content | post 1 | both |
| 💛 47k · 💙 36k · 👁 55K · 9:41 | content (reaction counts, views) + ui (time) | post 1 footer | both |
| 🤔 **Чи правда, що відкриється заклад мережі Taco Bull?** | content (bold) | post 2 title | both |
| По місцевим каналам поширюється новина, нібито відома мережа **Taco Bull** збирається відкрити дві локації - у **Ocean's Eleven Plaza** та **ТЦ Карнавал**. Нажаль, офіційного підтвердження поки що немає, але любителі мексиканської кухні можуть відвідати щось із нашого списку [Топ 5 місць з мексиканською їжею в місті]. | content (link) | post 2 | both |
| 💛 35k · 💙 31k · 👁 49K · 9:41 | content + ui | post 2 footer | both |
| 😳 **Легендарна книгарня Сторінка відкриє другий заклад.** | content (bold) | post 3 title | both |
| Одна з найдавніших книгарень міста - **Сторінка** - планує розширення. В другого закладу, назву якого поки не розкривають, буде той же формат - книгарня з примірниками від … (the rest is never shown untranslated) | content | post 3 | both |
| 📆 Events for the week of 15 - 21 of May | content (translation) | post 1 title, translated | both |
| May 15th, Monday | content | post 1 EN | both |
| The opening of a new exhibition in **The Clothed Room**. Archival works of Oleh Holosiy and a retrospective of the artist's paintings. On the opening day - a lecture from the curator Darina Perstnenko. | content | post 1 EN | both |
| May 17th, Wednesday | content | post 1 EN | both |
| A concert from **Daily Studies** in the new club **Whip and Pie**. Including all the old hits and the new album, only releasing online in a month. Tickets are almost out, so we recommend you hurry up. | content | post 1 EN | both |
| A screening of **Liechtenstein, Liechtenstein** in the **March** cinema with the director Hryhorio Lubich. Before the screening, a short Q&A session and the announcement of the director's new project. Tickets available at the [link]. | content | post 1 EN | both |
| May 19th, Friday | content | post 1 EN | both |
| The opening of a new restaurant **It's for the Guests** on Veytarska st. 21. The new project from the creators of **Table for Two** has been working in test mode but will now open to everyone. The menu includes quail with beet puree, risotto with mushrooms and eclairs with lavender cream. The restaurant is described as "high-end cuisine for a reasonable price". | content | post 1 EN | both |
| 🤔 **Is it true that Taco Bull is opening in the city?** | content | post 2 EN | both |
| Local channels are spreading news that the famous chain **Taco Bull** is going to open two branches here - in **Ocean's Eleven Plaza** and the **Carnival Mall**. Sadly, there is no official confirmation for now but lovers of Mexican cuisine can visit some place from our list [Top 5 places with Mexican food in the city]. | content | post 2 EN | both |
| 😳 **The legendary bookstore Page is opening a second store.** | content | post 3 EN | both |
| One of the city's oldest bookstores - **Page** - is planning an expansion. The second store, the name of which hasn't been revealed yet, will have the same format - a bookstores with releases from small publishers, a café with freshly roasted coffee and a small stage, where book presentations, poetry evenings and literary lectures will be held. The new store is set to open in the Podil area to cover a new part of town. More details coming soon. | content | post 3 EN | both |
| 💛 35k · 💙 31k · 👁 49K · 9:41 | content + ui | post 3 footer (fully visible at the f165 scroll stop) | both |
| 旅行讨论：中国 | content (group title; full-width colon) | banner title; nav/action bar title, screen B | both |
| 赵艺萌: 我会推荐北京：北京是一个高楼耸立 | content (sender "赵艺萌" + message preview, truncated by the banner) | banner body | both |
| now | ui | banner, top right | both |
| 512 members, 256 online | ui (counts are content; formats Members/Online) | nav/action bar subtitle, screen B | both |
| Melissa Chen | content (sender name, orange) | bubble 1 header; reply-quote name | both |
| 我一直想去中国，但我不太喜欢大城市。你能推荐一些能够放松度假的目的地吗？ | content | Melissa's message (ZH) | both |
| Wu Wei Qi | content (sender name, pink/red) | bubble 2 header | both |
| 我一直想去中国 | content (reply-quote excerpt) | bubble 2 quote (ZH) | both |
| 阳朔！那里非常适合背包客和自然爱好者，还有很多有趣的景点。乘船游览漓江可以欣赏到当地的崇山峻岭和绵延丘陵，令人惊叹。[shiba custom emoji] | content | Wu Wei Qi's message (ZH) | both |
| 9:41 | ui (message time) | both bubbles | both |
| I’ve always wanted to go to China, but big cities aren’t my thing. Any recommendations for a relaxing vacation? (curly apostrophes ’) | content | Melissa EN | both |
| I’ve always wanted to go to China... | content (quote, truncated with an ellipsis) | bubble 2 quote EN | both |
| Yangshuo! It’s perfect for backpackers and nature lovers, with plenty of entertaining attractions. Boat trips on the Li River offer amazing views of the craggy peaks and rolling hills that define the region. [shiba] | content | Wu Wei Qi EN | both |
| لطالما أردت الذهاب إلى الصين، ولكنّي لا أفضل المدن الكبيرة، هل من اقتراحاتٍ لأجل عطلةٍ مريحة؟ | content | Melissa AR | both |
| لطالما أردت الذهاب إلى الصين | content (quote) | bubble 2 quote AR | both |
| يانغشو! إنه مكان مثالي للرحالة ومحبي الطبيعة، ويحتوي على العديد من الوجهات الترفيهية، توفر رحلات القوارب على نهر Li مناظر رائعة للقمم الصخرية والتلال المنحدرة التي تحد المنطقة. [shiba] | content | Wu Wei Qi AR | both |
| Choose Another Language | ui | menu item 1 | iOS |
| Do Not Translate Chinese | ui (`Do Not Translate %@`) | menu item 2 | iOS |
| Hide | ui | menu item 3 | both |
| Translate to / English | ui (two-line item: title + grey subtitle) | menu item 1 | Android |
| Don’t translate Chinese | ui (`Don't translate %s`; rendered with a curly ’) | menu item 2 | Android |
| Back | ui | language list, first row (← icon) | both |
| English ✓ / Arabic / Chinese / French / German / Italian / Japanese | ui (language names) | language list (Japanese visible only on iOS, cut off) | both (Android shows up to Italian) |

## 5. Assets

| asset | type | description | animated | where | platform | source |
|---|---|---|---|---|---|---|
| Channel avatar | avatar | Photo of a vintage bicycle with a wicker front basket against a mustard-yellow wall, round crop | no | nav bar (iOS right, Android left) of «Чим займемось?» | both | custom content |
| Group avatar | avatar | Chinese flag (red with yellow stars) in a circle | no | nav/action bar of «旅行讨论：中国» | both | custom (a flag image, not an emoji avatar; an emoji/flag-style avatar could reproduce it) |
| Melissa Chen | avatar | Young East-Asian woman, long dark hair, light/white background | no | left of bubble 1 | both | custom photo |
| Wu Wei Qi | avatar | Young East-Asian man, dark tousled hair, smiling, teal/green background | no | left of bubble 2 | both | custom photo |
| 赵艺萌 (banner) | avatar | Young woman, long dark wavy hair, red lipstick, light-blue top, green foliage background | no | in-app banner | both | custom photo (this sender has no visible message in the chat) |
| 📆 calendar | custom emoji (animated) | Tear-off calendar flipping pages (shows "6", "28", "10" during the animation) | yes | start of post 1 title | both | Premium custom emoji; exact pack/document id unknown (looks like Telegram's animated emoji style) |
| 🤔 thinking face | emoji / custom emoji | Yellow thinking face | probably animated (cannot be confirmed from the frames) | post 2 title | both | unknown: animated custom emoji or plain emoji |
| 😳 flushed face | custom emoji (animated) | Yellow flushed face; its appearance changes between frames | yes (appears to change) | post 3 title | both | custom emoji, pack unknown |
| Shiba emoji | custom emoji (animated) | Orange Shiba Inu dog face; pose changes (paws over mouth → holding a heart/food) | yes | end of Wu Wei Qi's message | both | Premium custom emoji pack (unknown) |
| Heart-lantern sticker | sticker (animated, TGS) | Cute white-faced creature wearing a big red/orange heart-shaped "lantern" head, with floating pink hearts and yellow sparkles; tilts and sways | yes, loops | last message in the group (sender not visible) | both | Telegram sticker pack (unknown name) |
| 💛 / 💙 | reactions | Yellow heart and blue heart standard emoji reactions | no (static in frames) | channel post footers | both | Telegram standard reactions |
| Channel wallpaper | wallpaper | 4-colour gradient (yellow-green / cyan / blue) with a Telegram doodle pattern; the gradient phase shifts during translation | yes (gradient shift) | screen A | both | Telegram pattern wallpaper + custom colours; slug unknown |
| Group wallpaper | wallpaper | Gradient (orange / coral / pink / magenta) with the same doodle pattern (gamepads, candy, cakes, stars…) | yes (gradient shift on each translation) | screen B | both | Telegram pattern wallpaper + custom colours; slug unknown |
| Translate icon (A/文) | icon | Bar icon and menu icon | label/icon cross-fade | translate bar, menu | both | app bundle |
| Views (eye) icon | icon | Eye glyph before the view count in every channel-post footer | no | channel posts | both | app bundle |
| "…" circle / sliders icon | icon | Translate bar right button | no | translate bar | iOS "…" / Android sliders | app bundle |
| Hand / ⊗ / ← / ✓ icons | icons | Menu icons | no | menu | both | app bundle |
| Tap ring | overlay | Translucent light-blue ring | yes | 6 taps (see §3) | both | post-production (must be drawn by the demo/recording pipeline) |

## 6. Loop

- Seam: iOS **3.44**, Android **2.96**, so the loop is **not** perfect.
- The 10× difference image shows only faint edge outlines over the whole frame. This is a sub-pixel or residual offset left by the pop transition, which is still decelerating at f539 (motion 1.87/2.27), plus compression. The wallpaper doodle strip on the right differs more than the rest. Content, layout, strings and the translate-bar state are identical. Motion is continuous across the seam: the pop decays into frame 0 and the next scroll starts with an ease-in at f1.
- **What the old edit faked:** at f241 the channel was **translated**, but after the pop it is **untranslated** again with the bar reading "Translate to English". The scroll offset already matches, because row 6 scrolls back to the frame-0 offset before the push.
- **What has to equal frame 0 in the remake:** the channel's translation state is off; the list offset has the top of the Events post at the same y; the wallpaper gradient phase matches; the 📆 emoji is on the same animation frame; no banner, menu or ring is showing; the nav bar is identical.
- **How to design the return:**
  1. Keep the scenario as it is: tap 1 translates, scroll back to the start offset, open the group, push…, then pop.
  2. Just before the pop, reset the channel's translation in the demo script (`toggleTranslation(false)` for that peer) **without animation**, while it is hidden under the group.
  3. Restore the channel's exact frame-0 scroll offset and gradient phase. Alternatively, disable the background `animateEvent` for this recording, or re-seed the phase.
  4. Pop programmatically, with no visible tap, as in the original.
  5. Make the 📆 calendar loop phase-aligned: either hold it on a static frame (custom-emoji autoplay off) or make the clip length an integer multiple of its loop.
  6. End the pop so the final frame equals frame 0 to within ≤0.5. Ideally the pop settles 1–2 frames before f539, and those frames are still.
  
  An alternative (scenario change, not recommended): show the channel already translated at frame 0. That breaks the opening beat.

## 7. iOS vs Android

- **Scenario, order and timing:** identical (the same edit). Motion onsets agree within ±1–2 frames, for example the banner f199 on both (first visible frame checked natively on both clips), and the menu f363 / f364–366.
- **Android tap-ring centres** (720-px frame): tap 1 "Translate to English" ≈(360,230); banner ≈(375,155); tap 2 "Translate to English" ≈(390,225); sliders button ≈(650,225); menu item "Translate to / English" ≈(440,345); "Arabic" ≈(440,535). Same frame ranges as iOS.
- **Android status band:** ≈75–78 px (≈38 dp) of empty action-bar blue; the in-app banner on Android sits over the band and the action bar at y≈90–190.
- **Status bar:** iOS shows 9:41, signal, Wi-Fi and battery. Android shows an **empty blue band** with no icons.
- **Header:** iOS shows "‹ Back" text, a centred title and the avatar on the right. Android shows a blue action bar with ←, the avatar on the left, a left-aligned white title and ⋮.
- **Translate bar right button:** iOS "…" in a circle; Android sliders icon.
- **Menu wording and layout:**
  - iOS: "Choose Another Language" / "Do Not Translate Chinese" / "Hide", icons on the right.
  - Android: "Translate to" + subtitle "English" / "Don't translate Chinese" / "Hide", icons on the left.
  - Language list: iOS shows Back, English ✓, Arabic, Chinese, French, German, Italian, Japanese (cut off). Android shows the same up to Italian (cut off); the checkmark is blue on Android and black on iOS.
- **Text wrapping:** Android lines are slightly longer, so the posts wrap differently (for example "В програмі" sits on the previous line). Strings, counts and times are otherwise identical.
- **In-app banner:** on Android it is the **same iOS-style white banner** (composited). The Android app has no such Telegram-drawn banner; its "In-App Preview" posts a system heads-up notification instead.
- **Push/pop:** both use an iOS-style horizontal slide with dimming.

## 8. Old-design elements

- **iOS** (current builds are iOS 26-style, probably "glass"; verify in telegram-ios-master):
  - Nav bar: opaque/translucent strip with a text "Back" label, a centred two-line title and a separate full-width translate strip. Current versions likely use floating glass controls (a round back button with no text, a title pill). The exact look of the translate panel is **unknown, verify**.
  - Context menu: old flat white menu without blur. Current menus use a glass/blur style and add a **separator plus a "Translations are powered by #Cocoon. How does it work?" footer item** (`Conversation.Translation.CocoonInfo`, with an animated Cocoon emoji). The language list is pushed inside the menu (`TranslationLanguagesContextMenuContent`). Its order is selected/system languages first, then the supported list; names are localized via `Locale(identifier: UI language)`. The list may therefore differ from "English, Arabic, Chinese, French…".
  - Bubble shapes (tails), reaction chips, the views/time footer, the in-app notification banner and the "…" icon may all differ in the current design. **Verify.**
- **Android:**
  - Classic blue action bar and white translate bar with the sliders icon (`msg_mini_customize` is still used for Premium).
  - Popup menu style (`popup_fixed_alert4`). Menu item 1 is now "Translate To" (capital T, `R.string.TranslateTo`) with the subtitle language name.
  - Current builds add a **Cocoon "Translations are powered by 🥚 Cocoon. How does it work?"** item.
  - The status bar is missing (the remake needs a standard one).
  - The banner is fake (iOS style). Fonts, bubble and reaction-chip styling may differ; verify.
- **Both:**
  - The translation "dissolve into noisy blur" effect: it is **unknown** whether it is a native animation of the old builds or post-production. Current apps animate translation natively, but the look must be checked in the builds.
  - The gradient shift during translation is likely native on iOS: `ChatControllerNode` calls `backgroundNode.animateEvent` on list transition events.
  - The tap ring is post-production.

## 9. Demo-mode requirements

- **Account:** Premium (whole-chat translation is a Premium feature). App language English (later each locale). Translate-to language = the UI language. The "Do not translate" list must contain neither Ukrainian nor Chinese, and the "show translate button/bar" settings must be on. Server-config gates for chat translation must be on offline, and the translation bar must be forced visible for both peers.
- **Seeded channel «Чим займемось?»:** 439 093 subscribers, the bicycle avatar, the custom pattern gradient wallpaper. Posts in this order, all at 9:41: post 1 (Events), post 2 (Taco Bull), post 3 (bookstore), with entities (bold, italic, links, custom emoji 📆 / 🤔 / 😳), reactions 💛 / 💙 with counts and view counts as in §4. Seed enough content below post 3 so the scroll can reach it.
- **Seeded group «旅行讨论：中国»:** 512 members, 256 online, flag avatar, pink/orange gradient wallpaper. Messages: Melissa Chen (photo avatar, orange name colour); a reply from Wu Wei Qi (photo, pink name) quoting Melissa with the shiba custom emoji; the heart-lantern sticker. The incoming message from 赵艺萌 "我会推荐北京：北京是一个高楼耸立…" drives the banner. Decide whether it appears in the chat: in the old clip it does not, and the sticker is the last visible item.
- **Offline translation results:** a stored table mapping each message id to its translation per target language. At minimum: channel posts UK→EN; group messages ZH→EN and ZH→AR, including the reply-quote excerpts and with the custom emoji entity offsets preserved. Per locale: UK/ZH→<UI language> plus one "other" language (Arabic; for the Arabic locale choose another language).
- **Must work without network:** the translate bar and its toggle, the translation animation, the context menu and language list, the in-app notification (iOS native banner; on Android a local heads-up notification or another chosen equivalent), push and pop navigation, sticker and custom-emoji playback from local files.
- **Scripted interactions (frames at 60 fps):**
  - Programmatic scroll f1→165 (long ease-out), keeping its momentum while the translate tap happens.
  - Tap "Translate to English": ring f72–100, action at ≈f92.
  - Programmatic scroll back f166→211 to the exact start offset.
  - Deliver the notification and show the banner at f199.
  - Tap the banner: ring f220–247, action at f241, push.
  - Tap "Translate to English": ring f282–306, action at ≈f302.
  - Tap "…": ring f346–364, menu at f363.
  - Tap "Choose Another Language": ring f388–406, submenu at f406.
  - Tap "Arabic": ring f428–452, action at ≈f451.
  - Reset the channel translation and offset off-screen, then pop at f511 with no indicator, settling by f537–539.
  - The tap ring must be rendered by the demo overlay.

## 10. Localization

- **UI strings (language pack):**
  - iOS: `Conversation.Translation.TranslateTo` ("Translate to %@"), `Conversation.Translation.ShowOriginal`, `Conversation.Translation.ChooseLanguage`, `Conversation.Translation.DoNotTranslate` ("Do Not Translate %@"), `Conversation.Translation.Hide`, `Common.Back`, the language names, the subscribers/members/online subtitle formats, "now" in the banner, and the Cocoon footer item.
  - Android: `TranslateToButton` ("Translate to %s"), `ShowOriginalButton`, `TranslateTo` ("Translate To"), `DoNotTranslateLanguage` ("Don't translate %s"), `Hide`, `Back`, the language names, Subscribers/Members/Online, `CocoonPoweredBy`/`CocoonPoweredByLink`.
  - Number formatting ("439 093", "47k", "55K") follows the locale.
- **Content strings (per language):**
  - Channel title «Чим займемось?» and group title «旅行讨论：中国», plus the sender names Melissa Chen, Wu Wei Qi and 赵艺萌. These are probably kept as-is, because they show the *foreign* source.
  - **All translated texts**: the EN versions of the 3 posts and 2 messages, plus the reply quote. Each locale needs them in its own language, with bold, italic and link entities mapped. Each locale also needs the "second language" (AR) version, or a substitute.
  - The source texts (Ukrainian, Chinese) stay untranslated, but must not be in the UI language of that locale. For the Ukrainian and Chinese locales the source chats must change: for example, use a different source language such as German or Spanish, or "Do not translate" would hide the bar. Likewise the Arabic locale needs a second language other than Arabic.
- **Length and timing:**
  - Long button labels may wrap or truncate in the translate bar: "Translate to English" becomes e.g. "Übersetzen ins Englische" / "Перевести на русский".
  - "Do Not Translate Chinese" and "Choose Another Language" may become two lines and enlarge the menu, which moves the "Choose Another Language" tap target. The Arabic row's position depends on the localized sort order of the language list.
  - Longer translations change the bubble heights. The scroll distances (f1–165 down, f166–211 back) must be recomputed per locale, so that post 3 is reached and the scroll returns to the exact frame-0 offset.
  - RTL locales (ar, fa, he) mirror the bars and the menu side.

## 11. Verification

Independent check against the frames, motion.csv, ffprobe and the native frames (iOS f0, f162, f216, f276, f336, f486; Android f78, f228, f288, f354, f372, f396, f438; banner strips f196–204 on both).

Checked and confirmed:
- Format: ffprobe iOS 1178×1752, Android 720×1074, both yuv420p, 60/1 fps, 540 frames, 9.000 s. Seam values: iOS 3.43864, Android 2.95971.
- Region top, light theme, iOS status bar 9:41 / signal / Wi-Fi / battery on every frame (also under the banner, the push and the pop); Android status band empty blue.
- Motion: by the strict rule (≥10 frames < 0.3, then > 0.3) the clip has **no** onsets, because nothing is ever still for 10 frames (the sticker and 📆 emoji keep animating). With a relative rule, the onsets are f1 (scroll down), f166 (scroll back), f199 (banner, visible on the frames inside the scroll), f241 (banner out + push), f302 (group translation), f363/f364 (menu), f406 (submenu push), f452 (Arabic), f511 (pop). Each one matches a timeline row within ±1 frame on both platforms. No row lacks motion; tap rings only add 0.2–0.5 to the motion and are confirmed visually.
- Strings: every UK, EN, ZH and AR string in the table was compared with the native frames, and all of them match, including the counts, the 9:41 times, the menu items, the language lists (iOS up to Japanese, Android up to Italian) and the ✓ colour (black on iOS, blue on Android).
- The iOS tap-ring positions match the frames to within ≈30 px.

Corrected:
- The iOS status bar style was given as "light-content", but the glyphs are black (dark-content).
- The Android banner onset was given as f201. It is f199, the same as iOS.
- The menu onset on Android is f364–366, not f362.
- "f211–240 perfectly still" was wrong: motion is 0.15–0.75 there, with the ring and the emoji moving. Added a note that the periodic 12-frame spikes are I-frame artifacts.
- The Android tap coordinates and the band and banner geometry were promised in §7 but missing. They are now added.
- The group EN strings and the Android "Don’t translate Chinese" use curly apostrophes (’), so the table now uses them. The channel EN posts use straight ' as listed.
- The post 3 footer is fully visible at the f165 stop.
- The asset table was missing the views (eye) footer icon. It is now added.

Not resolvable from the frames: whether the Melissa AR text has "ولكنّي" or "ولكنِّي" (diacritics too small); whether the quote ellipsis is "..." or "…".

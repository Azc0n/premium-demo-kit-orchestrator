"""Build-only changes in a private copy of the Review 13 AVD client."""
from stage import *
def patch(p,before,after):
    text=p.read_text()
    if after in text:return
    assert text.count(before)==1,(p,before)
    p.write_text(text.replace(before,after))
base=Path(os.environ.get('PROMO_ANDROID_CLIENT',WORK/'client'))/'TMessagesProj/src/main/java/org/telegram'
editor=base/'ui/Components/AIEditorAlert.java'
patch(editor,'items.add(UItem.asShadow(22, ALWAYS_FOOTER));','items.add(UItem.asShadow(22, demoLabel("DemoEditorAlwaysFooter", ALWAYS_FOOTER)));')
patch(editor,'alwaysCell.setTextAndValueAndCheck(ALWAYS_TITLE, "", false','alwaysCell.setTextAndValueAndCheck(demoLabel("DemoEditorAlwaysTitle", ALWAYS_TITLE), "", false')
patch(editor,'    private boolean hasAlways() {','''    private static String demoLabel(String key, String fallback) {
        String value = LocaleController.nullable(getString(key));
        return TextUtils.isEmpty(value) ? fallback : value;
    }

    private boolean hasAlways() {''')
patch(editor,'s.label += " + Emoji";','s.label += " + " + getString(R.string.AIEditorEmojify);')
tr=base/'messenger/TranslateController.java'
patch(tr,'langs.addAll(RestrictedLanguagesSelectActivity.getRestrictedLanguages());','''langs.addAll(RestrictedLanguagesSelectActivity.getRestrictedLanguages());
            // Keep the demonstrated alternate language visible in a localized,
            // naturally sorted picker, even on a just-created AVD account.
            langs.add("ar".equals(Locale.getDefault().getLanguage()) ? "ja" : "ar");''')

fx=base/'messenger/promodemo/PromoDemoMessageEffects.java'
patch(fx, '        int n = 0;\n        for (TLRPC.TL_availableEffect e : effects.effects) {', '''        org.telegram.ui.Components.AnimatedEmojiDrawable.getDocumentFetcher(UserConfig.selectedAccount).putDocuments(effects.documents);
        int n = 0;
        for (TLRPC.TL_availableEffect e : effects.effects) {''')
gift=base/'ui/Stars/StarGiftSheet.java'
# The opaque emoji switcher uses an independent wall-clock animation on
# every update. Attach the exact winning symbol once throughout the spin.
patch(gift,'topView.setPattern(0, symbolRoller.current.attr, true);','topView.setPattern(0, planned > 0 ? symbolRoller.finish.attr : symbolRoller.current.attr, planned <= 0);')
patch(gift,'final int centerPatternColor = patternColors[patternColors.length / 2];','''final int centerPatternColor = imagesRollView.hasBackgrounds() ?
                    ColorUtils.blendARGB(backdrop[0].pattern_color | 0xFF000000, Color.WHITE, .14f) :
                    patternColors[patternColors.length / 2];''')
# Keep the actual Telegram drawables used by the upcoming view attached
# before the first visible capture. A bare document cache does not decode TGS.
for t,key in [('ALERT_EMOJI_STATUS','documentId'),('ALERT_PREVIEW_LARGE','emoji_id'),('ALERT_PREVIEW_LARGE','tone.emoji_id')]:
    patch(editor,'new AnimatedEmojiDrawable(AnimatedEmojiDrawable.CACHE_TYPE_'+t+', currentAccount, '+key+')','AnimatedEmojiDrawable.make(currentAccount, AnimatedEmojiDrawable.CACHE_TYPE_'+t+', '+key+')')
seeder=base/'messenger/promodemo/PromoDemoSeeder.java'
# A later module edits this block. Its name marks it as present.
if 'void warmCustomEmoji()' not in seeder.read_text():
    patch(seeder,'    private final Map<String, TLRPC.Document> customEmoji = new HashMap<>();','''    private final Map<String, TLRPC.Document> customEmoji = new HashMap<>();
    private final java.util.ArrayList<AnimatedEmojiDrawable> warmDrawables = new java.util.ArrayList<>();
    private android.view.View warmView;
    void warmCustomEmoji() {
        if (profile.raw == null || warmView != null) return;
        final org.json.JSONObject map = profile.raw.optJSONObject("customEmoji");
        if (map == null || map.length() == 0) return;
        warmView = new android.view.View(org.telegram.messenger.ApplicationLoader.applicationContext);
        final java.util.Iterator<String> keys = map.keys();
        while (keys.hasNext() && warmDrawables.size() < 80) {
            String key = keys.next();
            final boolean tone = key.startsWith("tone-");
            final TLRPC.Document document = customEmoji(key, "sun".equals(key) ? "🌞" : "moon".equals(key) ? "🌛" : "✨");
            if (document == null) continue;
            int[] modes = tone ?
                new int[]{AnimatedEmojiDrawable.CACHE_TYPE_ALERT_PREVIEW_LARGE, AnimatedEmojiDrawable.CACHE_TYPE_ALERT_EMOJI_STATUS} :
                new int[]{AnimatedEmojiDrawable.CACHE_TYPE_MESSAGES, AnimatedEmojiDrawable.CACHE_TYPE_EMOJI_STATUS};
            for (int mode : modes) {
                final AnimatedEmojiDrawable icon = AnimatedEmojiDrawable.make(ACCOUNT, mode, document);
                if (icon == null) continue;
                warmDrawables.add(icon);
                icon.addView(warmView);
            }
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "decoded custom emoji", "count", warmDrawables.size()));
    }''')
script=base/'messenger/promodemo/PromoDemoScript.java'
patch(script, '        positionStart();\n        // The last-seen demo opens a private chat', '''        AndroidUtilities.runOnUIThread(() -> {
            if (PromoDemo.getSeeder() != null) PromoDemo.getSeeder().warmCustomEmoji();
        });
        positionStart();
        // The last-seen demo opens a private chat''')
patch(script, '    private static final long FLASH_MS = 100;', '    private static final long FLASH_MS = 265;')
# A freshly added Always mode inserts an additional 90dp section and
# hides the underlying conversation. Keep the reviewed editor's height.
patch(editor,'return alwaysCell != null && onSendListener != null && !editing && !isRich() && dialogId != 0;',
'''return !org.telegram.messenger.promodemo.PromoDemoAiCompose.active() &&
            alwaysCell != null && onSendListener != null && !editing && !isRich() && dialogId != 0;''')
# A free-running content clock can land precisely on the present boundary for
# the whole clip. Bind its 60Hz phase to the same flash as the SDK recorder.
clock=base/'messenger/utils/Choreographer60FpsContent.java'
patch(script,'    private static long t0;', '    private static volatile long t0;')
patch(script,'    static long clipT0() {','    public static long clipT0() {')
patch(clock,'    private Choreographer60FpsContent() {','''    private long lastPromoSlot = Long.MIN_VALUE;
    private long lastPromoOrigin = Long.MIN_VALUE;
    private Choreographer60FpsContent() {''')
patch(clock,'''        if (mLastVsyncNs == 0) {''','''        final long origin = org.telegram.messenger.promodemo.PromoDemoScript.clipT0();
        final double scale = org.telegram.messenger.promodemo.PromoDemo.timeScale();
        if (origin > 0 && scale > 1.0) {
            // Run just after the half-frame. Both the sync sticker seeks
            // and the SDK now have 0.46 of a content frame to present.
            final long slot = (long) Math.floor((frameTimeNanos - origin * 1000000L) * (60.0 / (scale * 1e9)) + 0.46);
            if (slot != lastPromoSlot || origin != lastPromoOrigin) {
                lastPromoSlot = slot;
                lastPromoOrigin = origin;
                dispatchFrame(frameTimeNanos);
            }
            mLastVsyncNs = frameTimeNanos;
            mChoreographer.postFrameCallback(this);
            return;
        }
        if (mLastVsyncNs == 0) {''')
# Let the real ChatActivity blur factory own the tag strip, by profile.
tags=base/'messenger/promodemo/PromoDemoSavedTagsStage2.java'
patch(tags,'''    public static boolean opaqueTagStrip() {
        return section() != null;
    }''','''    public static boolean opaqueTagStrip() {
        final JSONObject settings = section();
        return settings != null && settings.optBoolean("opaqueTagStrip", true);
    }''')
# Gift provenance is a seeded account, so it must follow localized names.
arts=base/'messenger/promodemo/PromoDemoGifts.java'
patch(arts,'''    private static long contact(String name) {
        try {
            return PromoDemoScript.dialogId(name);''','''    private static long contact(String name) {
        try {
            final JSONObject data = manifest();
            if ("Roberto".equals(name) && data != null) {
                name = data.optString("promoArtist", name);
            }
            return PromoDemoScript.dialogId(name);''')
# On the mirrored files page the first byte is on the right. Anchor the
# pulse beside the label, so its enlarged amount grows away from the icon.
effects=base/'messenger/promodemo/PromoDemoEffects.java'
patch(effects,'            tv.setPivotX(0);','            tv.setPivotX(org.telegram.messenger.LocaleController.isRTL ? tv.getWidth() : 0);')
# Use the actual margin on the right for the lift. The Telegram chat
# header itself is left-anchored on both layouts; keep its receiver.
flight=base/'messenger/promodemo/PromoDemoAvatarFlight.java'
patch(flight,'''        float x = mix(mix(startX,65*dp,lift),landX,travel) + dp*35f*arc;
        float y = mix(startY,landY,travel);''','''        boolean rtl = startX > getWidth() * .5f;
        float liftedX = rtl ? getWidth() - 65*dp : 65*dp;
        float x = mix(mix(startX,liftedX,lift),landX,travel) + dp*(rtl ? 26f : 35f)*arc;
        float y = mix(startY,landY,travel) - (rtl ? dp*23f*arc : 0f);''')
# In an RTL text layout getLineLeft() already accounts for the blank
# part of the cell. Subtracting that space twice places the premium badge
# on top of the time instead of directly to the left of the display name.
cell=base/'ui/Cells/DialogCell.java'
patch(cell,'''                } else if (drawPremium) {
                    nameMuteLeft = (int) (nameLeft + (nameWidth - widthpx - left) - dp(24));
                    nameMutedIconLeft''','''                } else if (drawPremium) {
                    boolean promoRtl = org.telegram.messenger.promodemo.PromoDemoScript.isActive();
                    nameMuteLeft = (int) (nameLeft + (nameWidth - widthpx - (promoRtl ? 0 : left)) - dp(24));
                    nameMutedIconLeft''')

# Include the native collection pager used by the auxiliary profile pass.
sys.path.insert(0,str(PIPE/'review9/droid13'))
try:
    import collections8
    collections8.patch(base.parents[5])
finally:
    sys.path.pop(0)

# The Android Gradle plugin launches ninja directly. Limit compiler jobs
# independently of the Gradle task limit, leaving room for running AVDs.
cmake=base.parents[5]/'TMessagesProj/jni/CMakeLists.txt'
patch(cmake,'cmake_minimum_required(VERSION 3.16)','''cmake_minimum_required(VERSION 3.16)
set_property(GLOBAL APPEND PROPERTY JOB_POOLS promo_compile=2)
set(CMAKE_JOB_POOL_COMPILE promo_compile)''')

# Keep the six demo tones visible at the same centers in every language.
# Leave the production rows scrollable when installed outside the demo.
patch(editor, 'styleTabs = new Tabs(context, currentAccount, true, resourcesProvider);',
'''styleTabs = new Tabs(context, currentAccount, !promoFlowSheet, resourcesProvider);
        styleTabs.fixedDemoTones = promoFlowSheet;
        if (promoFlowSheet) {
            recyclerListView.setHorizontalScrollBarEnabled(false);
            recyclerListView.setVerticalScrollBarEnabled(false);
        }''')
patch(editor,'        private boolean divider;', '''        private boolean divider;
        private boolean fixedDemoTones;
        private int measuredToneWidth;''')
patch(editor, '                    int totalNaturalWidth = 0;', '''                    if (fixedDemoTones && horiz && getChildCount() > 0 && availableWidth > dp(64)) {
                        // Match the evenly spaced English row. Fit all titles
                        // with one font size, preserving native shaping.
                        final int room = (availableWidth - getPaddingLeft() - getPaddingRight()) / getChildCount();
                        final int inset = dp(3);
                        final Paint probe = new Paint(((Tab) getChildAt(0)).textView.getPaint());
                        probe.setTextSize(dp(12));
                        float widest = 1f;
                        for (int i = 0; i < getChildCount(); ++i) {
                            final Tab child = (Tab) getChildAt(i);
                            widest = Math.max(widest, probe.measureText(child.textView.getText().toString()));
                        }
                        final float textPx = Math.min(dp(12), Math.max(dp(10),
                            (float) Math.floor(dp(12) * (room - 2 * inset - 1) / widest)));
                        final Paint.FontMetricsInt metrics = probe.getFontMetricsInt();
                        for (int i = 0; i < getChildCount(); ++i) {
                            final Tab child = (Tab) getChildAt(i);
                            final LinearLayout.LayoutParams lp = (LinearLayout.LayoutParams) child.getLayoutParams();
                            lp.width = 0;
                            lp.weight = 1f;
                            child.setPadding(inset, 0, inset, 0);
                            if (child.textView.getTextSize() != textPx) {
                                child.textView.setHeight(metrics.bottom - metrics.top);
                                child.textView.setTextSize(TypedValue.COMPLEX_UNIT_PX, textPx);
                            }
                        }
                        super.onMeasure(widthMeasureSpec, heightMeasureSpec);
                        if (measuredToneWidth != availableWidth) {
                            measuredToneWidth = availableWidth;
                            android.util.Log.i("PromoDemo", "tone row cells=" + getChildCount()
                                + " width=" + availableWidth + " room=" + room + " textPx=" + textPx
                                + " gap=" + (room - widest * textPx / dp(12)));
                        }
                        return;
                    }
                    int totalNaturalWidth = 0;''')
# A single preview and reel order for every language. Limit this to the
# upgradable-gift sheet. Other bags in the app keep their normal shuffle.
bag=base/'ui/Stars/BagRandomizer.java'
patch(bag,'    public BagRandomizer(List<T> items) {','''    private final boolean orderedPreview;
    public BagRandomizer(List<T> items) {
        this(items, false);
    }

    public BagRandomizer(List<T> items, boolean orderedPreview) {
        this.orderedPreview = orderedPreview;''')
patch(bag,'        Collections.shuffle(shuffledBag, random);','        if (!orderedPreview) Collections.shuffle(shuffledBag, random);')
patch(gift, '''            models = new BagRandomizer(findAttributes(sampleAttributes, TL_stars.starGiftAttributeModel.class));
            patterns = new BagRandomizer(findAttributes(sampleAttributes, TL_stars.starGiftAttributePattern.class));
            backdrops = new BagRandomizer(findAttributes(sampleAttributes, TL_stars.starGiftAttributeBackdrop.class));''','''            final boolean preview = org.telegram.messenger.promodemo.PromoDemoGifts.active();
            models = new BagRandomizer(findAttributes(sampleAttributes, TL_stars.starGiftAttributeModel.class), preview);
            patterns = new BagRandomizer(findAttributes(sampleAttributes, TL_stars.starGiftAttributePattern.class), preview);
            backdrops = new BagRandomizer(findAttributes(sampleAttributes, TL_stars.starGiftAttributeBackdrop.class), preview);
            if (preview) {
                // The English shot opens on Midnight over a green field.
                for (int i = 0; i < 3; ++i) models.next();
                backdrops.next();
                titleView[page].setIncludeFontPadding(false);
                // Arabic and Persian need the full descender box. Borrow the extra
                // baseline space from this single-line subtitle to keep the same sheet.
                final String promoLanguage = LocaleController.getInstance().getCurrentLocale().getLanguage();
                final boolean promoTallTitle = ("ar".equals(promoLanguage) || "fa".equals(promoLanguage));
                titleView[page].setHeight(dp(promoTallTitle ? 30 : 24));
                subtitleView[page].setIncludeFontPadding(false);
                subtitleView[page].setHeight(dp(promoTallTitle ? 31 : 37));
                if (android.os.Build.VERSION.SDK_INT >= 28) {
                    subtitleView[page].setFallbackLineSpacing(false);
                    subtitleView[page].setLineHeight(dp(18));
                }
                android.util.Log.i("PromoDemo", "gift premiere=" + models.getNext().name
                        + " backdrop=" + backdrops.getNext().name + " rowDp=67");
            }''')
patch(gift,'            AndroidUtilities.runOnUIThread(checkToRotateRunnable, 2500);\n\n            invalidate();','''            if (!preview) AndroidUtilities.runOnUIThread(checkToRotateRunnable, 2500);

            invalidate();''')
patch(gift,'                final ArrayList<Integer> loadedIndices = new ArrayList<>();','''                // All sample stickers have been preloaded by Roller's
                // preview. Cache completion order must not change the reel.
                if (org.telegram.messenger.promodemo.PromoDemoGifts.active() && !attributes.isEmpty()) {
                    lastNextIndex = (lastNextIndex + 1) % attributes.size();
                    return attributes.get(lastNextIndex);
                }
                final ArrayList<Integer> loadedIndices = new ArrayList<>();''')
feature=base/'ui/bots/AffiliateProgramFragment.java'
patch(feature,'        public void set(int iconResId, CharSequence title, CharSequence text) {','''        private boolean promoGift;
        private int promoHeight;
        public void usePromoGiftHeight() {
            promoGift = true;
            getLayoutParams().height = dp(67);
            final FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) textLayout.getLayoutParams();
            lp.topMargin = lp.bottomMargin = dp(3);
            for (TextView view : new TextView[] {titleView, textView}) {
                view.setIncludeFontPadding(false);
                if (android.os.Build.VERSION.SDK_INT >= 28) {
                    view.setFallbackLineSpacing(false);
                    view.setLineHeight(dp(17));
                }
            }
        }

        @Override
        protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
            super.onMeasure(widthMeasureSpec, heightMeasureSpec);
            if (!promoGift || getMeasuredWidth() < dp(260)) return;
            // Never ellipsize a translated benefit. Prefer the original
            // 14sp and reduce only if the measured paragraph needs a 3rd line.
            while (textView.getLineCount() > 2 && textView.getTextSize() > dp(12)) {
                textView.setTextSize(TypedValue.COMPLEX_UNIT_PX, textView.getTextSize() - 1f);
                super.onMeasure(widthMeasureSpec, heightMeasureSpec);
            }
            if (promoHeight != getMeasuredHeight() && textView.getLineCount() > 0) {
                promoHeight = getMeasuredHeight();
                android.util.Log.i("PromoDemo", "gift row=" + promoHeight
                        + " lines=" + textView.getLineCount() + " title=" + titleView.getLineCount()
                        + " textPx=" + textView.getTextSize());
            }
        }

        public void set(int iconResId, CharSequence title, CharSequence text) {''')
bind='        upgradeLayout.addView(upgradeFeatureCells[2], LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));'
patch(gift,bind,bind+'''
        if (promoDemoInCrop) {
            for (AffiliateProgramFragment.FeatureCell row : upgradeFeatureCells) row.usePromoGiftHeight();
        }''')
# Reserve the complete status-bar band throughout the native transition.
# Match all screen positions to the same anchors as the rolling gift.
patch(gift,'            top += getBottomInset() * currentPage.at(PAGE_CRAFTING);','''            top += getBottomInset() * currentPage.at(PAGE_CRAFTING);
            if (promoDemoInCrop && currentPage != null && (currentPage.to(PAGE_INFO) || currentPage.to(PAGE_UPGRADE))) {
                // Native bottom-sheet translation handles entry and exit.
                // lastTop interpolation below handles the page transition.
                top = dp(currentPage.to(PAGE_UPGRADE) || getUniqueGift() != null ? 44 : 88);
            }''')
patch(gift,'                subtitleView[page].setText(subtitle);','''                if (page == PAGE_INFO && org.telegram.messenger.promodemo.PromoDemoGifts.active()) {
                    titleView[page].setIncludeFontPadding(false);
                    // Arabic and Persian need the full descender box. Borrow the extra
                    // baseline space from this single-line subtitle to keep the same sheet.
                    final String promoLanguage = LocaleController.getInstance().getCurrentLocale().getLanguage();
                    final boolean promoTallTitle = backdrop[page] == null && ("ar".equals(promoLanguage) || "fa".equals(promoLanguage));
                    titleView[page].setHeight(dp(promoTallTitle ? 30 : 24));
                    subtitleView[page].setIncludeFontPadding(false);
                    subtitleView[page].setHeight(dp(backdrop[page] != null ? 18 : promoTallTitle ? 31 : 37));
                    if (android.os.Build.VERSION.SDK_INT >= 28) {
                        subtitleView[page].setFallbackLineSpacing(false);
                        subtitleView[page].setLineHeight(dp(18));
                    }
                }
                subtitleView[page].setText(subtitle);''')
patch(gift,'        tableView = new TableView(context, resourcesProvider);','''        tableView = new TableView(context, resourcesProvider) {
            // Use the same line boxes as the English table, even with
            // Arabic and Korean fallback fonts. Leave native spans intact.
            private void promoMetrics(View v) {
                if (v instanceof TextView) {
                    final TextView text = (TextView) v;
                    text.setIncludeFontPadding(false);
                    text.setGravity(Gravity.CENTER_VERTICAL | (text.getGravity() & Gravity.RELATIVE_HORIZONTAL_GRAVITY_MASK));
                    if (android.os.Build.VERSION.SDK_INT >= 28) text.setFallbackLineSpacing(false);
                    text.setHeight(dp(18.67f) + text.getPaddingTop() + text.getPaddingBottom());
                } else if (v instanceof ViewGroup) {
                    final ViewGroup g = (ViewGroup) v;
                    for (int i = 0; i < g.getChildCount(); ++i) promoMetrics(g.getChildAt(i));
                }
            }
            @Override public void onViewAdded(View child) {
                super.onViewAdded(child);
                if (promoDemoInCrop && child instanceof TableRow) promoMetrics(child);
            }
        };''')
intro=base/'ui/Stars/StarsIntroActivity.java'
patch(intro,'''        if (!gift.sold_out) {
            StarsController.getInstance(currentAccount).getStarGift(gift.id, remoteGift -> {''','''        if (!gift.sold_out && !org.telegram.messenger.promodemo.PromoDemoGifts.active()) {
            StarsController.getInstance(currentAccount).getStarGift(gift.id, remoteGift -> {''')

banner=base/'messenger/promodemo/PromoDemoBanner.java'
patch(banner,'        now.setText("now");','''        now.setText(org.telegram.messenger.LocaleController.getString(org.telegram.messenger.R.string.ShortNow));''')
patch(banner,'        now.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 13);','''        now.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 13);
        // The timestamp is longer in French and Belarusian. Reserve its
        // measured width so the chat title never draws through the time.
        final int right = Math.max(AndroidUtilities.dp(44),
                (int) Math.ceil(now.getPaint().measureText(now.getText().toString())) + AndroidUtilities.dp(10));
        ((LinearLayout.LayoutParams) titleView.getLayoutParams()).rightMargin = right;
        android.util.Log.i("PromoDemo", "banner ShortNow=" + now.getText() + " rightPx=" + right);''')

# BusinessBotButton reserves just 64 dp including the two 13 dp insets. The
# clickable drawable itself hugs the current text, so give its layout room
# for both states, and hit-test the drawn pill throughout the switch.
bot_panel=base/'ui/Business/BusinessBotButton.java'
patch(bot_panel, 'addView(pauseButton, LayoutHelper.createFrame(64, 28,', '''final android.text.TextPaint buttonPaint = pauseButton.getDrawable().getPaint();
        final float longest = Math.max(buttonPaint.measureText(LocaleController.getString(R.string.BizBotStart)),
                buttonPaint.measureText(LocaleController.getString(R.string.BizBotStop)));
        final int slot = Math.max(64, 30 + (int) Math.ceil(longest / AndroidUtilities.density));
        addView(pauseButton, LayoutHelper.createFrame(slot, 28,''')
# This bar has fixed physical avatar and action positions. Keep native
# bidi shaping, but start the labels beside the avatar in every language.
for field in ('titleView', 'subtitleView'):
    line = f'        {field}.adaptWidth = false;'
    patch(bot_panel, line, line + f'\n        {field}.setGravity(Gravity.LEFT);')
targets=base/'messenger/promodemo/PromoDemoTargets.java'
patch(targets,'            return center(pill);','''            if (pill instanceof org.telegram.ui.Components.ClickableAnimatedTextView) {
                final android.graphics.Rect hit = ((org.telegram.ui.Components.ClickableAnimatedTextView) pill).getClickBounds();
                if (!hit.isEmpty()) {
                    final int[] offset = new int[2];
                    pill.getLocationInWindow(offset);
                    return new PromoDemoAutopilot.Point(offset[0] + hit.exactCenterX(), offset[1] + hit.exactCenterY(), pill.getRootView());
                }
            }
            return center(pill);''')

# Review 16. Keep visual order within numeric values in RTL locales.
patch(base/'ui/Cells/SlideIntChooseView.java',
      'valueText = new AnimatedTextView(context, false, true, true);',
      'valueText = new AnimatedTextView(context, LocaleController.isRTL, true, true);')
patch(base/'ui/Cells/SharingLiveLocationCell.java',
      'nameTextView.setScrollNonFitText(true);',
      'nameTextView.setScrollNonFitText(!LocaleController.isRTL);')
# In scripted chats the seeded translation state is authoritative. Avoid
# a second asynchronous entry from language detection on mixed-language text.
patch(tr, 'private void checkLanguage(MessageObject messageObject) {',
      '''private void checkLanguage(MessageObject messageObject) {
        if (org.telegram.messenger.promodemo.PromoDemo.isEnabled()) return;''')
patch(base/'ui/PeerColorActivity.java',
      'offText.draw(canvas, getMeasuredWidth() - offText.getWidth() - dp(19),',
      'offText.draw(canvas, LocaleController.isRTL ? dp(19) : getMeasuredWidth() - offText.getWidth() - dp(19),')
patch(base/'ui/Stories/recorder/SliderView.java',
      'text2.setOverrideFullWidth(AndroidUtilities.displaySize.x);',
      '''text2.setOverrideFullWidth(AndroidUtilities.displaySize.x);
            if (LocaleController.isRTL) text2.setGravity(Gravity.LEFT);''')
# The two physical ends of a correction can be in either order.
patch(base/'ui/Components/SquigglyLinesSpan.java',
      '''                span.draw(
                    canvas,
                    layout.getLineBottom(line) - dp(1),
                    layout.getPrimaryHorizontal(line == lineStart ? start : layout.getLineStart(line)),
                    layout.getPrimaryHorizontal(line == lineEnd ? end : layout.getLineEnd(line) - 1)
                );''',
      '''                final float a = layout.getPrimaryHorizontal(line == lineStart ? start : layout.getLineStart(line));
                final float b = layout.getPrimaryHorizontal(line == lineEnd ? end : layout.getLineEnd(line) - 1);
                span.draw(canvas, layout.getLineBottom(line) - dp(1), Math.min(a, b), Math.max(a, b));''')
detail=base/'ui/Components/TranslateAlert3.java'
patch(detail,
      'canvas.saveLayerAlpha(getScrollX(), 0, getScrollX() + getWidth() - w, getHeight(), 0xFF, Canvas.ALL_SAVE_FLAG);',
      '''final boolean rtl = LocaleController.isRTL;
                    final int left = getScrollX() + (rtl ? w : 0);
                    final int right = getScrollX() + getWidth() - (rtl ? 0 : w);
                    canvas.saveLayerAlpha(left, 0, right, getHeight(), 0xFF, Canvas.ALL_SAVE_FLAG);
                    canvas.clipRect(left, 0, right, getHeight());''')
patch(detail,
      '''AndroidUtilities.rectTmp.set(getWidth() - w - dp(24), 0, getWidth() - w, getHeight());
                    clip.draw(canvas, AndroidUtilities.rectTmp, GradientClip.RIGHT, 1.0f);''',
      '''AndroidUtilities.rectTmp.set(rtl ? left : right - dp(24), 0, rtl ? left + dp(24) : right, getHeight());
                    clip.draw(canvas, AndroidUtilities.rectTmp, rtl ? GradientClip.LEFT : GradientClip.RIGHT, 1.0f);''')
patch(detail, 'addView(moreView, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, 18, Gravity.RIGHT | Gravity.TOP,',
      'addView(moreView, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, 18, (LocaleController.isRTL ? Gravity.LEFT : Gravity.RIGHT) | Gravity.TOP,')
patch(detail, 'addView(copyButton, LayoutHelper.createFrame(38, 38, Gravity.BOTTOM | Gravity.RIGHT, 0, 0, -20 + 4, -16 + 4));',
      '''addView(copyButton, LayoutHelper.createFrame(38, 38, Gravity.BOTTOM | (LocaleController.isRTL ? Gravity.LEFT : Gravity.RIGHT),
                    LocaleController.isRTL ? -16 : 0, 0, LocaleController.isRTL ? 0 : -16, -12));''')
for amount in ('38','inFix ? 3 : 38'):
    patch(detail, f'textViewLayoutParams.rightMargin = dp({amount});',
          f'''textViewLayoutParams.leftMargin = LocaleController.isRTL ? dp({amount}) : 0;
                textViewLayoutParams.rightMargin = LocaleController.isRTL ? 0 : dp({amount});''')
# Match the text and icon columns for upgrade features in an RTL sheet.
features=base/'ui/bots/AffiliateProgramFragment.java'
patch(features,
      'addView(imageView, LayoutHelper.createFrame(24, 24, Gravity.TOP | Gravity.LEFT, 20, 2 + 9.46f, 0, 0));',
      '''final boolean rtl = LocaleController.isRTL;
            addView(imageView, LayoutHelper.createFrame(24, 24, Gravity.TOP | (rtl ? Gravity.RIGHT : Gravity.LEFT),
                    rtl ? 0 : 20, 2 + 9.46f, rtl ? 20 : 0, 0));''')
patch(features,
      'Gravity.CENTER_VERTICAL | Gravity.FILL_HORIZONTAL, 64, compact ? 2 : 2 + 7.8f, 24, compact ? 4 : 2 + 7.8f));',
      'Gravity.CENTER_VERTICAL | Gravity.FILL_HORIZONTAL, rtl ? 24 : 64, compact ? 2 : 2 + 7.8f, rtl ? 64 : 24, compact ? 4 : 2 + 7.8f));')
patch(features,'textLayout.addView(titleView, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.FILL_HORIZONTAL | Gravity.TOP, 0, 0, 0, 1));',
      '''if (rtl) titleView.setGravity(Gravity.RIGHT);
            textLayout.addView(titleView, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.FILL_HORIZONTAL | Gravity.TOP, 0, 0, 0, 1));''')
# Intervals between active-speaker samples must fit under the voice timeout.
patch(base/'messenger/promodemo/PromoDemoVideoChat.java','if (frames[0]++ % 6 != 0)', 'if (frames[0]++ % 2 != 0)')

# The owner's name is an RTL run with an inline portrait at its right.
# Place the native status holder at the other end. SimpleTextView draws
# *both* holders relative to its inner origin, before its 12 dp padding.
table = base/'ui/Components/TableView.java'
patch(table, '        emojiDrawable.offset(dp(12), 0);',
      '''        emojiDrawable.offset(dp(12), 0);
        final boolean promoLeftStatus = LocaleController.isRTL && org.telegram.messenger.promodemo.PromoDemoGifts.active();
        final java.util.function.Consumer<Drawable> promoSetStatus = icon -> {
            if (promoLeftStatus) textView.setLeftDrawable(icon);
            else textView.setRightDrawable(icon);
        };''')
for prefix in ('emojiDrawable.setParticles(DialogObject.isEmojiStatusCollectible(emoji_status), true);',
               'emojiDrawable.setParticles(false, true);'):
    patch(table, prefix+'\n                textView.setRightDrawable(emojiDrawable);',
          prefix+'\n                promoSetStatus.accept(emojiDrawable);')
patch(table, '                textView.setRightDrawable(null);',
      '                promoSetStatus.accept(null);')
patch(table, '        updateStatus.run(null);\n        textView.setRightDrawable(emojiDrawable);',
      '        updateStatus.run(null);\n        promoSetStatus.accept(emojiDrawable);')

# Keep previous packs warm as well. The localized keyboard can scroll
# into the next two rows before the first visible frame of the picker.
patch(base/'messenger/promodemo/PromoDemoEmoji.java',
      '&& !"MadEmoji".equals(name) && !"RoboEmoji".equals(name)) continue;',
      '''&& !"MadEmoji".equals(name) && !"RoboEmoji".equals(name)
                        && !"FredThePug".equals(name) && !"FoxEmoji".equals(name)) continue;''')

# Keep the upgrade celebration and the finished model visible, without
# obscuring the native attributes table with a second confirmation.
patch(gift, '''                getBulletinFactory()
                    .createSimpleBulletin(R.raw.gift_upgrade, getString(R.string.Gift2UpgradedTitle),''',
      '''                if (!org.telegram.messenger.promodemo.PromoDemoGifts.active()) getBulletinFactory()
                    .createSimpleBulletin(R.raw.gift_upgrade, getString(R.string.Gift2UpgradedTitle),''')

# A translated block grows from its current top. RecyclerView would
# otherwise move the first message upward while a longer reply relayouts,
# then the scripted scroll would move that same message back down.
script = base/'messenger/promodemo/PromoDemoScript.java'
patch(script, '            case "resetTranslation": {', '''            case "holdTranslationY": {
                final int index = params.getInt("message");
                final long deadline = SystemClock.uptimeMillis() + PromoDemo.scaledDuration(params.getInt("ms"));
                ui(() -> {
                    holdTranslationY(index, deadline);
                    return null;
                });
                break;
            }
            case "resetTranslation": {''')
patch(script, '    private static void deliver(JSONObject params) {', '''    private static void holdTranslationY(int index, long deadline) {
        final ChatActivity chat = PromoDemoTargets.chat();
        if (chat == null || chat.getChatListView() == null) {
            throw new PromoDemoTargets.NotFound("Missing translation list");
        }
        final RecyclerView list = chat.getChatListView();
        final org.telegram.messenger.MessageObject anchor = PromoDemoTargets.message(chat, index, null, "translated message");
        final org.telegram.ui.Cells.ChatMessageCell first = anyCellOf(chat, anchor);
        if (first == null) throw new PromoDemoTargets.NotFound("Missing translation anchor");
        final float top = first.getY() + first.getBackgroundDrawableTop();
        log(obj("event", "holdTranslationY", "message", index, "top", top));
        list.getViewTreeObserver().addOnPreDrawListener(new android.view.ViewTreeObserver.OnPreDrawListener() {
            @Override
            public boolean onPreDraw() {
                if (SystemClock.uptimeMillis() >= deadline || !list.isAttachedToWindow()) {
                    if (list.getViewTreeObserver().isAlive()) list.getViewTreeObserver().removeOnPreDrawListener(this);
                    return true;
                }
                final org.telegram.ui.Cells.ChatMessageCell cell = anyCellOf(chat, anchor);
                if (cell != null && !list.isComputingLayout()) {
                    final int dy = Math.round(cell.getY() + cell.getBackgroundDrawableTop() - top);
                    if (dy != 0) list.scrollBy(0, dy);
                }
                return true;
            }
        });
    }

    private static void deliver(JSONObject params) {''')

# In seeded chats the visible original and its nested quote can reference
# the same MessageObject. RecyclerView binds the reply first. Its update
# then consumes the translation change, leaving the original bubble at
# the old size even though it already draws the new, longer text.
patch(base/'ui/ChatActivity.java',
      '''                    if (cellMessageObject.updateTranslation(false)) {
                        update = true;
                        ArrayList<Integer> dependentMessages = replyMessageOwners.get(cellMessageObject.getId());''',
      '''                    if (cellMessageObject.updateTranslation(false) ||
                            (org.telegram.messenger.promodemo.PromoDemo.isEnabled() &&
                             cellMessageObject.messageOwner.translatedText != null)) {
                        update = true;
                        ArrayList<Integer> dependentMessages = replyMessageOwners.get(cellMessageObject.getId());''')

# The native send preview normally has much more vertical room. In the tall
# crop, the expanded grid shares the same window as the localized draft.
# Move the original views on the picker's own animator so hit testing and
# EmojiAnimationsOverlay.getLocationOnScreen() agree with the visible cell.
preview = base/'ui/MessageSendPreview.java'
anchor = '            protected void onShownCustomEmojiReactionDialog() {'
patch(preview, anchor, '''            public void setCustomEmojiEnterProgress(float progress) {
                super.setCustomEmojiEnterProgress(progress);
                if (!org.telegram.messenger.promodemo.PromoDemoMessageEffects.active()
                        || mainMessageCell == null || sendButton == null || chatListView == null) return;
                if (progress == 0f) {
                    if (draftOffset > 0f) {
                        chatListView.setY(draftTop);
                        sendButton.setY(buttonTop);
                        draftOffset = 0f;
                    }
                    return;
                }
                if (draftOffset == 0f && getReactionsWindow() != null) {
                    View grid = getReactionsWindow().containerView;
                    if (grid == null || grid.getHeight() == 0) return;
                    int[] position = new int[2];
                    grid.getLocationOnScreen(position);
                    int edge = position[1] + grid.getHeight();
                    mainMessageCell.getLocationOnScreen(position);
                    draftTop = chatListView.getY();
                    buttonTop = sendButton.getY();
                    draftOffset = Math.max(0, edge + dp(8) - position[1]);
                }
                if (draftOffset > 0f) {
                    chatListView.setY(draftTop + draftOffset * progress);
                    sendButton.setY(buttonTop + draftOffset * progress);
                }
            }

            private float draftTop, buttonTop, draftOffset;

            @Override
            protected void onShownCustomEmojiReactionDialog() {''')

# Review 17 additions. Each module receives the same idempotent patch().
import importlib
for name in ('client_chat','client_screens','client_settings'):
    importlib.import_module(name).apply(base,patch)

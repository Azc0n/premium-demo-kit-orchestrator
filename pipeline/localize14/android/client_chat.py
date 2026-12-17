"""Review 17 client changes for chat history, message and service card scenes. Idempotent, called by patch_client.py."""
from pathlib import Path

DEMO = 'org.telegram.messenger.promodemo.PromoDemo'
SCENE = 'org.telegram.messenger.promodemo.PromoDemoChatScene'


def scroll_indicators(base, patch):
    """No scroll indicator belongs in a promo take, whichever view is scrolling.

    Chat, dialog and sheet lists are RecyclerListViews. The article editor and
    the settings panels use framework views, whose thumb comes from the theme.
    """
    recycler = base/'ui/Components/RecyclerListView.java'
    patch(recycler, 'super.setVerticalScrollBarEnabled(verticalScrollBarEnabled);',
          f'super.setVerticalScrollBarEnabled(verticalScrollBarEnabled && !{DEMO}.isEnabled());')
    # The draggable date and letter handle is a separate child view.
    patch(recycler, '''        protected void onDraw(Canvas canvas) {
            int topPadding = usePadding ? getPaddingTop() : 0;''',
          f'''        protected void onDraw(Canvas canvas) {{
            if ({DEMO}.isEnabled()) return;
            int topPadding = usePadding ? getPaddingTop() : 0;''')
    styles = base.parents[2]/'res/values-v31/styles.xml'
    for theme, parent in (('Theme.TMessages.Start', 'Light'), ('Theme.TMessages', 'Light'),
                          ('Theme.TMessages.Dark', 'DayNight')):
        head = f'    <style name="{theme}" parent="Theme.AppCompat.{parent}">\n'
        patch(styles, head, head+''.join(
            f'        <item name="android:scrollbarThumb{axis}">@android:color/transparent</item>\n'
            for axis in ('Vertical', 'Horizontal')))


def scripted_scroll(base, patch):
    """Scroll beats with params.clipGrid hold one position per clip frame."""
    script = base/'messenger/promodemo/PromoDemoScript.java'
    patch(script, '''                    final float[] dyPx = ui(() -> {
                        final float[] d = scrollMessageTo(n, y, false);''',
          '''                    final float[] dyPx = ui(() -> {
                        final float[] d = PromoDemoChatScene.distanceTo(b.params);''')
    patch(script, '''                        final android.view.animation.Interpolator in = "linear".equals(ease) ?''',
          '''                        final android.view.animation.Interpolator in = "fling".equals(ease) ? FLING : "linear".equals(ease) ?''')
    patch(script, 'PromoDemoTargets.list(name).smoothScrollBy(0, Math.round(d[0]), durationMs, in);',
          'PromoDemoTargets.list(name).smoothScrollBy(0, Math.round(d[0]), durationMs, onGrid(in, b));')
    patch(script, '''                final android.view.animation.Interpolator byEase = "fling".equals(b.easing) ? (android.view.animation.Interpolator) t -> {
                            // no_ads: a run-up from a third of the top speed, then a long decay (as the iOS demo's "fling")
                            final double u = t < 0.15 ? 0.35 * t + (0.65 / 0.3) * t * t : t - 0.04875;
                            return (float) (1.0 - Math.pow(1.0 - u / 0.95125, 3.5));
                        } : ''', '''                final android.view.animation.Interpolator byEase = "fling".equals(b.easing) ? FLING : ''')
    patch(script, '                    list.smoothScrollBy(0, by, durationMs, byEase);',
          '                    list.smoothScrollBy(0, by, durationMs, onGrid(byEase, b));')
    patch(script, '    private static void holdTranslationY(int index, long deadline) {',
          '''    /** no_ads: a run-up from a third of the top speed, then a long decay (as the iOS demo's "fling"). */
    private static final android.view.animation.Interpolator FLING = t -> {
        final double u = t < 0.15 ? 0.35 * t + (0.65 / 0.3) * t * t : t - 0.04875;
        return (float) (1.0 - Math.pow(1.0 - u / 0.95125, 3.5));
    };

    private static android.view.animation.Interpolator onGrid(android.view.animation.Interpolator curve, Beat b) {
        return curve != null && b.duration > 0 && b.params != null && b.params.optBoolean("clipGrid", false)
                ? PromoDemoChatScene.onClipGrid(curve, b.t, b.duration) : curve;
    }

    private static void holdTranslationY(int index, long deadline) {''')
    patch(script, '            case "holdTranslationY": {', '''            case "measureTravel":
            case "veilBelow":
            case "hideSticker":
            case "seekVideo":
                ui(() -> {
                    if ("measureTravel".equals(name)) PromoDemoChatScene.measureTravel(params);
                    else if ("veilBelow".equals(name)) PromoDemoChatScene.veilBelow(params);
                    else if ("seekVideo".equals(name)) PromoDemoChatScene.seekVideo(params);
                    else PromoDemoChatScene.hideSticker(params);
                    return null;
                });
                break;
            case "holdTranslationY": {''')


def message_rows(base, patch):
    """Rows the script hides or fades keep their place in the list."""
    chat = base/'ui/ChatActivity.java'
    patch(chat, '''            public boolean drawChild(Canvas canvas, View child, long drawingTime) {
                if (isSkeletonVisible()) {''', f'''            public boolean drawChild(Canvas canvas, View child, long drawingTime) {{
                final float rowAlpha = {SCENE}.rowAlpha(child);
                if (rowAlpha <= 0f) return false;
                if (rowAlpha >= 1f) return drawChatRow(canvas, child, drawingTime);
                final int saved = canvas.saveLayerAlpha(0, 0, getWidth(), getHeight(), Math.round(255 * rowAlpha), Canvas.ALL_SAVE_FLAG);
                final boolean more = drawChatRow(canvas, child, drawingTime);
                canvas.restoreToCount(saved);
                return more;
            }}

            private boolean drawChatRow(Canvas canvas, View child, long drawingTime) {{
                if (isSkeletonVisible()) {{''')


def voice_flight(base, patch):
    """The record button flies into the sent message, as in the product.

    Over a glass input the button does not wait for the message at all, and over
    a plain one only half a second of real time. The recorder inserts the
    message a little later, so the flight was dropped in a slowed take.
    """
    enter = base/'ui/Components/ChatActivityEnterView.java'
    patch(enter, '            }, shouldDrawBackground ? 500 : 0);',
          f'            }}, {DEMO}.isEnabled() ? {DEMO}.scaledDuration(500) : shouldDrawBackground ? 500 : 0);')


def service_plates(base, patch):
    """One opaque fill of blurred wallpaper for every plate over the chat background."""
    chat = base/'ui/ChatActivity.java'
    patch(chat, '''            if (parentThemeDelegate != null) return;

            int[] result = AndroidUtilities.calcDrawableColor(backgroundDrawable);''',
          f'''            if (parentThemeDelegate != null) return;
            final boolean photoSet = wallpaper != null && !wallpaper.pattern;
            final Drawable scenePaper = {SCENE}.servicePaper(org.telegram.messenger.promodemo.PromoDemoSceneWallpaper.forChat(
                    dialog_id, chatTheme == null ? null : chatTheme.getEmoticon(), photoSet), backgroundDrawable instanceof ChatBackgroundDrawable && photoSet);
            if (scenePaper != null) backgroundDrawable = scenePaper;

            int[] result = AndroidUtilities.calcDrawableColor(backgroundDrawable);''')
    # The fill has to carry white digits on its own, without the pattern below.
    patch(chat, '''                    colorMatrix.setSaturation(1.6f);
                    AndroidUtilities.multiplyBrightnessColorMatrix(colorMatrix, isDark ? .9f : .84f);
                    AndroidUtilities.adjustBrightnessColorMatrix(colorMatrix, isDark ? +.04f : +.06f);''', f'''                    final boolean wholePlate = scenePaper != null;
                    colorMatrix.setSaturation(wholePlate ? 1.9f : 1.6f);
                    AndroidUtilities.multiplyBrightnessColorMatrix(colorMatrix, wholePlate ? .77f : isDark ? .9f : .84f);
                    AndroidUtilities.adjustBrightnessColorMatrix(colorMatrix, wholePlate ? 0f : isDark ? +.04f : +.06f);''')
    # A change of wallpaper fades the fill with the background behind it.
    patch(chat, '            } else if (drawServiceGradient && backgroundDrawable instanceof MotionBackgroundDrawable) {\n                startServiceBitmap',
          f'''            }} else if ({SCENE}.serviceGlass() && serviceBackground.getSource() != null) {{
                startServiceBitmap = serviceBackground.getSource();
            }} else if (drawServiceGradient && backgroundDrawable instanceof MotionBackgroundDrawable) {{
                startServiceBitmap''')
    cell = base/'ui/Cells/ChatMessageCell.java'
    patch(cell, 'paint.setAlpha((int) (oldAlpha * timeAlpha * alpha * .6f));',
          f'final boolean wholePlate = currentMessageObject.shouldDrawWithoutBackground() && {SCENE}.serviceGlass();\n'
          '            paint.setAlpha((int) (oldAlpha * timeAlpha * alpha * (wholePlate ? 1f : .6f)));')
    patch(cell, '                r = dp(4) + (currentMessageObject != null && currentMessageObject.isAnyKindOfSticker() ? dp(8) : 0);',
          '                r = dp(wholePlate ? 9 : 4) + (currentMessageObject != null && currentMessageObject.isAnyKindOfSticker() ? dp(8) : 0);')
    patch(cell, 'canvas.drawRoundRect(rect, dp(6), dp(6), getServicePaint(ServiceType.ACTION, timeAlpha * 0.5f * (1f - getVideoTranscriptionProgress())));',
          f'''final boolean wholePlate = {SCENE}.serviceGlass();
                    canvas.drawRoundRect(rect, dp(wholePlate ? 9 : 6), dp(wholePlate ? 9 : 6),
                            getServicePaint(ServiceType.ACTION, timeAlpha * (wholePlate ? 1f : 0.5f) * (1f - getVideoTranscriptionProgress())));''')
    # A slowed ripple stays on the round button as a grey haze.
    patch(base/'ui/Components/TranscribeButton.java', '        if (selectorDrawable != null) {\n            selectorDrawable.setBounds(bounds);',
          f'        if (selectorDrawable != null && !(backgroundBack > .5f && {SCENE}.serviceGlass())) {{\n            selectorDrawable.setBounds(bounds);')
    # The emoji sheets know the heart without its variation selector. The draft in
    # the menu keeps its plain look, its row already marks the chosen effect.
    patch(cell, 'effectDrawable.set(Emoji.getEmojiDrawable(effect.emoticon), animated);',
          '''Drawable effectIcon = Emoji.getEmojiDrawable(effect.emoticon);
                    if (effectIcon == null && !currentMessageObject.sendPreview) effectIcon = Emoji.getEmojiDrawable(effect.emoticon.replace("\\uFE0F", ""));
                    effectDrawable.set(effectIcon, animated);''')


def attachment_pages(base, patch):
    """Gallery and files as two pages side by side. The sheet keeps its edge."""
    sheet = base/'ui/Components/ChatAttachAlert.java'
    patch(sheet, '''                nextAttachLayout.setAlpha(value);
                currentAttachLayout.setAlpha(1f - value);''', f'''                final boolean slide = {SCENE}.attachmentSlide();
                nextAttachLayout.setAlpha(slide ? 1f : value);
                currentAttachLayout.setAlpha(slide ? 1f : 1f - value);
                if (slide) {{
                    final int width = Math.max(nextAttachLayout.getWidth(), currentAttachLayout.getWidth());
                    currentAttachLayout.setTranslationX(-width * value);
                    nextAttachLayout.setTranslationX(width * (1f - value));
                }}''')
    patch(sheet, '                    sheetMetrics.switchDip = value;', '                    sheetMetrics.switchDip = slide ? 0f : value;')
    patch(sheet, '''                        final float dip = dp(SWITCH_DIP_DP);
                        SpringAnimation springAnimation''', f'''                        if ({SCENE}.attachmentSlide()) {{
                            m.switching = false;
                            m.switchDip = 0;
                            nextAttachLayout.setTranslationY(0);
                            nextAttachLayout.onContainerTranslationUpdated();
                            containerView.invalidate();
                            onEnd.run();
                            fromLayout.setTranslationY(0);
                            fromLayout.setTranslationX(0);
                            updateSelectedPosition();
                            return;
                        }}
                        final float dip = dp(SWITCH_DIP_DP);
                        SpringAnimation springAnimation''')
    patch(sheet, '''                viewChangeAnimator = animator;
                ATTACH_ALERT_LAYOUT_TRANSLATION.set(currentAttachLayout, 0f);''', f'''                if ({SCENE}.attachmentSlide()) {{
                    animator.setDuration(430);
                    animator.setInterpolator(new CubicBezierInterpolator(.3, .1, .15, 1));
                }}
                viewChangeAnimator = animator;
                ATTACH_ALERT_LAYOUT_TRANSLATION.set(currentAttachLayout, 0f);''')


def sponsored_post(base, patch):
    """no_ads: the closed card leaves at once, both copies of a post have one height."""
    chat = base/'ui/ChatActivity.java'
    patch(chat, '            list.getOverlay().add(card);\n            cell.setSponsoredMessageVisible(false, false);',
          f'''            if ({SCENE}.cutSponsored()) {{
                {SCENE}.cut(message);
                return true;
            }}
            list.getOverlay().add(card);
            cell.setSponsoredMessageVisible(false, false);''')
    patch(chat, '''            if (lifted) {
                removeMessageObject(selectedObject);''', f'''            if (lifted) {{
                final int follower = {SCENE}.rowAfterCut(messages.indexOf(selectedObject));
                removeMessageObject(selectedObject);
                if (follower >= 0 && chatAdapter != null) chatAdapter.notifyItemChanged(chatAdapter.messagesStartRow + follower);''')
    patch(base/'ui/Cells/ChatMessageCell.java', '        boolean needAuthorName = isNeedAuthorName();',
          f'        boolean needAuthorName = isNeedAuthorName() && !{SCENE}.plainPosts();')


def reaction_burst(base, patch):
    """infinite_reactions: the copies flying around a large reaction are not cut off while it shrinks."""
    patch(base/'ui/Components/Reactions/ReactionsEffectOverlay.java', '                windowView.addView(effectImageView);\n',
          '                windowView.addView(effectImageView);\n                // A fading view is cut at its bounds, the copies fly past them.\n                if (org.telegram.messenger.promodemo.PromoDemo.isEnabled()) effectImageView.forceHasOverlappingRendering(false);\n')


def apply(base, patch):
    source = Path(__file__).resolve().parent/'client/PromoDemoChatScene.java'
    target = base/'messenger/promodemo'/source.name
    if not target.exists() or target.read_bytes() != source.read_bytes():
        target.write_bytes(source.read_bytes())
    scroll_indicators(base, patch)
    scripted_scroll(base, patch)
    message_rows(base, patch)
    voice_flight(base, patch)
    service_plates(base, patch)
    attachment_pages(base, patch)
    sponsored_post(base, patch)
    reaction_burst(base, patch)

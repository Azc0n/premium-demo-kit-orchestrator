"""Review 17 client changes for profile, picker, link and checklist scenes. Idempotent, called by patch_client.py."""
PROMO = 'org.telegram.messenger.promodemo.'


def heading_emoji(base, patch):
    """Resize the inline flag together with the heading, not on the next rebind."""
    patch(base/'ui/iv/RichTextCell.java', '            span.scale = .85f;\n',
          '''            // The span was created with the metrics of the body text.
            span.replaceFontMetrics(metrics);
            span.scale = .85f;
''')


def empty_palette(base, patch):
    """A profile page without any palette colors has no grid row: no rule and no gutter above the first card."""
    patch(base/'ui/PeerColorActivity.java', '            colorPickerRow = rowCount++;\n',
          '''            final MessagesController.PeerColors palette = type == PAGE_NAME ? getMessagesController().peerColors : getMessagesController().profilePeerColors;
            colorPickerRow = palette == null || palette.colors.isEmpty() ? -1 : rowCount++;
''')


def status_picker(base, patch):
    """The stock 20% shade, and recent statuses decoded before the first opening.

    The emulator composes a translucent window dim twice: the take shows 60% of
    black where the device reports 20%. Draw the same shade in the activity.
    """
    windows = base/'messenger/promodemo/PromoDemoWindows.java'
    patch(windows, '    private static final ArrayList<Entry> entries = new ArrayList<>();', '''    private static final long SHADE_MS = 200;

    /** UI thread. The stock window dim as a layer of the activity, or null outside the demo. */
    public static View shade(float amount) {
        final org.telegram.ui.LaunchActivity activity = org.telegram.ui.LaunchActivity.instance;
        if (!PromoDemo.isEnabled() || activity == null) return null;
        final View layer = new View(activity) {
            @Override
            public void draw(android.graphics.Canvas canvas) {
                // The duration preview blurs a software snapshot of the undimmed screen.
                if (canvas.isHardwareAccelerated()) super.draw(canvas);
            }
        };
        layer.setBackgroundColor(0xff000000);
        layer.setAlpha(0f);
        ((android.view.ViewGroup) activity.getWindow().getDecorView()).addView(layer,
                new android.widget.FrameLayout.LayoutParams(-1, -1));
        layer.animate().alpha(amount).setDuration(SHADE_MS).start();
        return layer;
    }

    /** UI thread. Fades out a {@link #shade} together with its popup. */
    public static void unshade(View layer) {
        if (layer == null) return;
        layer.animate().alpha(0f).setDuration(SHADE_MS).withEndAction(() -> {
            if (layer.getParent() instanceof android.view.ViewGroup) {
                ((android.view.ViewGroup) layer.getParent()).removeView(layer);
            }
        }).start();
    }

    private static final ArrayList<Entry> entries = new ArrayList<>();''')
    dialog = base/'ui/SelectAnimatedEmojiDialog.java'
    patch(dialog, '        public void dimBehind() {', '''        private View promoShade;

        public void dimBehind() {''')
    patch(dialog, '''            p.flags |= WindowManager.LayoutParams.FLAG_DIM_BEHIND;
            p.dimAmount = .2f;
            // The popup takes focus''', f'''            promoShade = {PROMO}PromoDemoWindows.shade(.2f);
            if (promoShade == null) {{
                p.flags |= WindowManager.LayoutParams.FLAG_DIM_BEHIND;
                p.dimAmount = .2f;
            }}
            // The popup takes focus''')
    patch(dialog, '''        private void dismissDim() {
            View container = getContentView().getRootView();''', f'''        private void dismissDim() {{
            {PROMO}PromoDemoWindows.unshade(promoShade);
            promoShade = null;
            View container = getContentView().getRootView();''')
    patch(base/'messenger/promodemo/PromoDemoSeeder.java',
          '                new int[]{AnimatedEmojiDrawable.CACHE_TYPE_MESSAGES, AnimatedEmojiDrawable.CACHE_TYPE_EMOJI_STATUS};',
          '''                profile.raw.has("defaultStatusEmoji") ?
                new int[]{AnimatedEmojiDrawable.CACHE_TYPE_KEYBOARD, AnimatedEmojiDrawable.CACHE_TYPE_EMOJI_STATUS} :
                new int[]{AnimatedEmojiDrawable.CACHE_TYPE_MESSAGES, AnimatedEmojiDrawable.CACHE_TYPE_EMOJI_STATUS};''')


def call_speaker(base, patch):
    """One state for the staged speaker.

    A row drops to "listening" after 500 ms of wall time without a voice level.
    In a slowed take that happens between two samples of the same phrase.
    """
    patch(base/'messenger/promodemo/PromoDemoVideoChat.java',
          '    /** VoIPService.onCreate: no foreground notification', '''    /** GroupCallUserCell: the staged speaker talks for the whole call, whatever the gap between two voice levels. */
    public static boolean isSpeaker(@Nullable TLRPC.GroupCallParticipant participant) {
        return PromoDemo.isEnabled() && stagedChatId != 0 && speakerSource != 0
                && participant != null && participant.source == speakerSource;
    }

    /** VoIPService.onCreate: no foreground notification''')
    cell = base/'ui/Cells/GroupCallUserCell.java'
    patch(cell, '''    private Runnable updateRunnable = () -> {
        isSpeaking = false;''', f'''    private Runnable updateRunnable = () -> {{
        if ({PROMO}PromoDemoVideoChat.isSpeaker(this.participant)) {{
            updateRunnableScheduled = false;
            return;
        }}
        isSpeaking = false;''')
    patch(cell, '        TLRPC.GroupCallParticipant newParticipant = currentCall.participants.get(MessageObject.getPeerId(participant.peer));',
          f'''        if ({PROMO}PromoDemoVideoChat.isSpeaker(participant)) {{
            isSpeaking = true;
            hasVoice = true;
        }}

        TLRPC.GroupCallParticipant newParticipant = currentCall.participants.get(MessageObject.getPeerId(participant.peer));''')


def caret(base, patch):
    """Blink the painted insertion bar with the cadence of the paired iOS field."""
    roll = base/'messenger/promodemo/PromoDemoRollIn.java'
    patch(roll, '    /** The demonstration does not present an IME, so the field itself remains', '''    private static final java.util.WeakHashMap<EditText, long[]> edits = new java.util.WeakHashMap<>();
    private static final double CARET_HOLD = .4, CARET_FADE = 5. / 60., CARET_RETURN = .95;
    private static final long EMOJI_FLIGHT_MS = 270;

    /**
     * Profile visualClock "caretBlink": solid for 0.4 s after an edit, then one blink per second with 5-frame fades.
     * A custom emoji counts as typed once its flight from the keyboard has landed.
     */
    private static float caretAlpha(EditText field, boolean typing) {
        if (VisualClock.option("caretBlink", 0) == 0) return 1f;
        field.postInvalidateOnAnimation();
        final long now = android.os.SystemClock.uptimeMillis();
        long[] edit = edits.get(field);
        if (edit == null) edits.put(field, edit = new long[]{0, now});
        if (typing || edit[0] != field.length()) {
            edit[0] = field.length();
            edit[1] = now + (typing ? 0 : PromoDemo.scaledDuration(EMOJI_FLIGHT_MS));
        }
        final double still = (now - edit[1]) / 1000. / PromoDemo.timeScale();
        if (still < CARET_HOLD) return 1f;
        final double phase = still % 1.;
        // The return starts before the end of one cycle and finishes in the next.
        if (phase < CARET_RETURN + CARET_FADE - 1.) return (float) ((phase + 1. - CARET_RETURN) / CARET_FADE);
        if (phase < CARET_HOLD) return 1f;
        if (phase < CARET_HOLD + CARET_FADE) return (float) (1. - (phase - CARET_HOLD) / CARET_FADE);
        return phase < CARET_RETURN ? 0f : (float) ((phase - CARET_RETURN) / CARET_FADE);
    }

    /** The demonstration does not present an IME, so the field itself remains''')
    patch(roll, '        if (r != null) p.setAlpha(Math.min(255,(int)(shown*255f)));',
          '''        if (r != null) p.setAlpha(Math.min(255,(int)(shown*255f)));
        p.setAlpha(Math.round(p.getAlpha() * caretAlpha(field, r != null)));''')


def sticker_entrance(base, patch):
    """Fade the sticker on top of the restored history in as one image.

    The list slides in with the sticker's previous phase, and the phase is set
    a few frames later. Keep the cell transparent until then.
    """
    script = base/'messenger/promodemo/PromoDemoScript.java'
    patch(script, '''            final float[] slid = {0f};
            final android.widget.ImageView cover''', '''            final float[] slid = {0f, 0f}; // eased and linear progress
            final android.widget.ImageView cover''')
    patch(script, '''            list.setTranslationY(baseY + distance);
            final android.animation.ValueAnimator a = android.animation.ValueAnimator.ofFloat(0f, 1f);
            a.setDuration((long) (duration * 1000));''', '''            list.setTranslationY(baseY + distance);
            // params.fadeSticker [from, to]: clip seconds of the slide over which the oldest message appears
            final org.json.JSONArray fade = params != null ? params.optJSONArray("fadeSticker") : null;
            final org.telegram.messenger.MessageObject[] oldest = {null};
            for (org.telegram.messenger.MessageObject m : chat.messages) {
                if (m != null && !m.isDateObject && m.messageOwner != null && m.messageOwner.action == null) oldest[0] = m;
            }
            final Runnable appear = () -> {
                final org.telegram.ui.Cells.ChatMessageCell cell = fade != null ? anyCellOf(chat, oldest[0]) : null;
                if (cell == null) return;
                final double at = slid[1] * duration;
                final float t = (float) Math.max(0., Math.min(1., (at - fade.optDouble(0)) / (fade.optDouble(1) - fade.optDouble(0))));
                cell.setAlpha(t * t * (3f - 2f * t));
            };
            appear.run();
            final android.animation.ValueAnimator a = android.animation.ValueAnimator.ofFloat(0f, 1f);
            a.setDuration((long) (duration * 1000));''')
    patch(script, '''                slid[0] = (float) v.getAnimatedValue();
                place.run();
                ride.run();''', '''                slid[0] = (float) v.getAnimatedValue();
                slid[1] = v.getDuration() > 0 ? Math.min(1f, v.getCurrentPlayTime() / (float) v.getDuration()) : 1f;
                appear.run();
                place.run();
                ride.run();''')
    patch(script, '''                public void onAnimationEnd(android.animation.Animator animation) {
                    list.setTranslationY(baseY);
                    parent.removeView(cover);''', '''                public void onAnimationEnd(android.animation.Animator animation) {
                    slid[1] = 1f;
                    appear.run();
                    list.setTranslationY(baseY);
                    parent.removeView(cover);''')


def card_glass(base, patch):
    """Cards over the chat wallpaper in the paired iOS tone, from the first frame.

    The product samples the wallpaper for service colors after the transition
    and then recolors the card. Measured on the iOS pair, its glass is the
    blurred wallpaper with 1.25 of the saturation, 0.93 of the luminance and
    an offset of -28.
    """
    card = base/'ui/Components/ChatGreetingsView.java'
    patch(card, '        public void draw(android.view.View card, Canvas canvas, int radius) {',
          '''        /** Profile visualClock "cardTone": the darker, more saturated glass of the paired iOS card. */
        public static boolean toned() {
            return org.telegram.messenger.promodemo.VisualClock.option("cardTone", 0) > 0;
        }
        private static android.graphics.ColorFilter tone() {
            final float saturation = 1.25f, gain = .93f, offset = -28f;
            final float[] luma = {.2126f, .7152f, .0722f};
            final float[] m = new float[20];
            for (int row = 0; row < 3; ++row) {
                for (int column = 0; column < 3; ++column) {
                    m[row * 5 + column] = (row == column ? saturation : 0f) + (gain - saturation) * luma[column];
                }
                m[row * 5 + 4] = offset;
            }
            m[18] = 1f;
            return new android.graphics.ColorMatrixColorFilter(m);
        }
        public void draw(android.view.View card, Canvas canvas, int radius) {''')
    patch(card, '            demoCardTexture.setShader(glass);', '''            demoCardTexture.setShader(glass);
            if (toned()) {
                if (demoCardTexture.getColorFilter() == null) demoCardTexture.setColorFilter(tone());
                // The card moves over the wallpaper while its chat slides in. Sample every position.
                card.postInvalidateOnAnimation();
            }''')
    patch(card, '            canvas.drawRoundRect(0,0,getWidth(),getHeight(),dp(16),dp(16),demoCardPaint);',
          '            if (!PromoCardBackdrop.toned()) canvas.drawRoundRect(0,0,getWidth(),getHeight(),dp(16),dp(16),demoCardPaint);')
    link = base/'ui/Business/BusinessLinksEmptyView.java'
    patch(link, '            canvas.drawRoundRect(0, 0, getWidth(), getHeight(), dp(24), dp(24), demoTint);',
          '''            if (!ChatGreetingsView.PromoCardBackdrop.toned()) {
                canvas.drawRoundRect(0, 0, getWidth(), getHeight(), dp(24), dp(24), demoTint);
            }''')
    patch(link, '    @Override\n    protected void dispatchDraw(android.graphics.Canvas canvas) {', '''    @Override
    public void setBackground(android.graphics.drawable.Drawable background) {
        // The service drawable under the glass changes color when the chat's own wallpaper is sampled.
        super.setBackground(ChatGreetingsView.PromoCardBackdrop.toned() ? null : background);
    }

    @Override
    protected void dispatchDraw(android.graphics.Canvas canvas) {''')


def premium_lock(base, patch):
    """Replay the stock lock animation on the closed chat at a scripted moment, as the iOS pair does.

    Both clients ship the same Lottie. Android plays it once while the chat opens, before the take begins.
    """
    card = base/'ui/Components/ChatGreetingsView.java'
    patch(card, '            premiumIconView.playAnimation();\n            if (premiumTextView == null) {',
          '''            premiumIconView.playAnimation();
            promoLock = new java.lang.ref.WeakReference<>(premiumIconView);
            if (premiumTextView == null) {''')
    patch(card, '    public void resetPremiumLock() {', '''    private static java.lang.ref.WeakReference<RLottieImageView> promoLock;

    /** Script command "playPremiumLock": the lock on screen opens and closes once. */
    public static boolean playPromoLock() {
        final RLottieImageView icon = promoLock != null ? promoLock.get() : null;
        if (icon == null || !icon.isAttachedToWindow()) return false;
        icon.setProgress(0);
        icon.playAnimation();
        return true;
    }

    public void resetPremiumLock() {''')
    patch(base/'messenger/promodemo/PromoDemoScript.java', '            case "fadeEmojiEffects": {', '''            case "playPremiumLock": {
                if (!Boolean.TRUE.equals(ui(org.telegram.ui.Components.ChatGreetingsView::playPromoLock))) {
                    throw new PromoDemoTargets.NotFound("playPremiumLock: no locked chat on screen");
                }
                log(obj("event", "premium lock"));
                break;
            }
            case "fadeEmojiEffects": {''')


def apply(base, patch):
    heading_emoji(base, patch)
    empty_palette(base, patch)
    status_picker(base, patch)
    call_speaker(base, patch)
    caret(base, patch)
    sticker_entrance(base, patch)
    card_glass(base, patch)
    premium_lock(base, patch)

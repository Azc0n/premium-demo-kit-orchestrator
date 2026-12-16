package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.graphics.RenderEffect;
import android.graphics.Shader;
import android.os.Build;
import android.os.SystemClock;
import android.view.Choreographer;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.ChatGreetingsView;
import org.telegram.ui.LaunchActivity;

import java.util.function.Supplier;

/**
 * business_intro (stage 2, DECISIONS 37, see Q12 in STAGE2-PLAN): the chats switch as the old clip's did — the old card's
 * title, text and sticker go first (wiped away top to bottom, line after line), the old chat's name fades, then the chat
 * dissolves into the next one, whose name and card content come in after it (title, text, sticker in turn): never two
 * cards' texts, never two names at once.
 * <p>
 * The wipe and the name fade run on the old chat itself, live ({@code ChatGreetingsView.promoDemoWipe}); once its card is
 * empty the window is copied (PixelCopy), the copy laid over it, and the next chat pushed underneath with its name and card
 * content hidden until their turn; the copy fades out. (Two copies — the old chat as it was, and with its content hidden
 * for a moment — put that hidden moment on screen for two display frames, and at 5x the capture caught it: an empty card
 * for one clip frame, take bi_and_s2_4 f286.) Frames count on the demo clock in continuous time.
 */
final class PromoDemoChatDissolve {

    // V5: Overlapping fade waves (no empty blank-card gap between outgoing & incoming business intros!)
    private static final float WIPE_TO = 0.60f;
    private static final float OLD_NAME_FROM = 0.118f, OLD_NAME_TO = 0.31f;
    /** the old chat is copied and the next one pushed while text still cross-dissolves cleanly */
    private static final float SWITCH_AT = 0.344f;
    private static final float COVER_TO = 0.594f;
    private static final float NEW_NAME_FROM = 0.29f, NEW_NAME_TO = 0.604f;
    private static final float NEW_TITLE_FROM = 0.238f, NEW_TITLE_TO = 0.608f;
    private static final float NEW_TEXT_FROM = 0.298f, NEW_TEXT_TO = 0.73f;
    private static final float NEW_STICKER_FROM = 0.485f, NEW_STICKER_TO = 0.96f;

    private static ChatGreetingsView greetings(ChatActivity chat) {
        final View container = chat != null ? chat.promoDemoGreetingsView() : null;
        if (container == null) {
            return null;
        }
        final java.util.List<View> found = new java.util.ArrayList<>();
        PromoDemoTargets.collect(container, found, v -> v instanceof ChatGreetingsView);
        return found.isEmpty() ? null : (ChatGreetingsView) found.get(0);
    }

    /** The intro card's three parts (title, text, sticker) in a chat, or null while it has none. */
    private static View[] cardParts(ChatActivity chat) {
        final ChatGreetingsView g = greetings(chat);
        if (g == null || g.getChildCount() < 3) {
            return null;
        }
        return new View[]{g.getChildAt(0), g.getChildAt(1), g.getChildAt(2)};
    }

    private static View name(ChatActivity chat) {
        return chat != null ? chat.getAvatarContainer() : null;
    }

    private static float ramp(double t, float from, float to) {
        return (float) Math.max(0.0, Math.min(1.0, (t - from) / (to - from)));
    }

    /** Each TextView retains its measured spans, line breaks and emoji throughout the reveal. */
    private static final class LetterWave {
        private android.widget.TextView label;
        private CharSequence original;
        private final java.util.ArrayList<PromoDemoRollIn.RollInSpan> spans = new java.util.ArrayList<>();
        void update(View v, float t, boolean incoming) {
            if (!(v instanceof android.widget.TextView)) {
                v.setAlpha(incoming ? t : 1f - t);
                return;
            }
            if (label != v) {
                label = (android.widget.TextView) v;
                original = label.getText();
                if (original == null || original.length() == 0) {
                    label = null;
                    return;
                }
                spans.clear();
                android.text.SpannableString styled = new android.text.SpannableString(original);
                java.text.BreakIterator it = java.text.BreakIterator.getCharacterInstance();
                it.setText(original.toString());
                for (int i = it.first(), j = it.next(); j != java.text.BreakIterator.DONE; i = j, j = it.next()) {
                    if (Character.isWhitespace(original.charAt(i))) continue;
                    PromoDemoRollIn.RollInSpan glyph = new PromoDemoRollIn.RollInSpan();
                    styled.setSpan(glyph, i, j, android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    spans.add(glyph);
                }
                label.setText(styled, android.widget.TextView.BufferType.SPANNABLE);
                label.setAlpha(1f);
            }
            float step = (incoming ? .46f : .325f) / Math.max(1, spans.size() - 1);
            for (int i = 0; i < spans.size(); i++) {
                float p = Math.max(0f, Math.min(1f, (t - i*step) / (incoming ? .54f : .675f)));
                // The outgoing letters have already settled by hand-off. A
                // short overlap with the same-baseline incoming wave avoids
                // freezing partial words in the old window capture.
                spans.get(i).progress = incoming ? p : 1f - p;
            }
            label.invalidate();
        }
        void clear() {
            if (label != null) {
                label.setText(original);
                label = null;
            }
        }
    }

    private static void setBlur(View v, float radiusPx) {
        if (v == null || Build.VERSION.SDK_INT < 31) {
            return;
        }
        if (radiusPx > 0.6f) {
            v.setRenderEffect(RenderEffect.createBlurEffect(radiusPx, radiusPx, Shader.TileMode.CLAMP));
        } else {
            v.setRenderEffect(null);
        }
    }

    /**
     * Called on the script thread; everything else runs on the UI thread. {@code open} pushes the next chat (on the UI
     * thread) and returns it; the previous chat is removed from the stack at the end.
     */
    static void run(Supplier<ChatActivity> open, float settle, float fade) {
        PromoDemoScript.ui(() -> {
            final BaseFragment last = LaunchActivity.getLastFragment();
            final ChatActivity previous = last instanceof ChatActivity ? (ChatActivity) last : null;
            final ViewGroup decor = (ViewGroup) LaunchActivity.instance.getWindow().getDecorView();
            final double frames = Math.max(2, fade * 60.0);
            final double settleFrames = settle * 60.0;
            final double frameMs = 1000.0 / 60.0 * PromoDemo.timeScale();
            final long[] start = {-1};
            final boolean[] copying = {false};
            final ImageView[] cover = {null};
            final ChatActivity[] next = {null};
            final LetterWave outTitle = new LetterWave(), outBody = new LetterWave();
            final LetterWave inTitle = new LetterWave(), inBody = new LetterWave();
            final double[] coverFrom = {SWITCH_AT};
            final Choreographer.FrameCallback[] tick = new Choreographer.FrameCallback[1];
            tick[0] = frameTimeNanos -> {
                final long now = SystemClock.uptimeMillis();
                if (start[0] < 0) {
                    start[0] = now;
                }
                // continuous clip time (a rounded frame count can leave two captured clip frames on one step at 5x)
                final double t = Math.max(0.0, Math.min(1.0, ((now - start[0]) / frameMs - settleFrames) / frames));
                if (next[0] == null) {
                    // phase 1, on the live old chat (V4: localized blur + sticker shrink + vertical title lift)
                    final ChatGreetingsView g = greetings(previous);
                    if (g != null) {
                        g.promoDemoWipe = -1f;
                        g.invalidate();
                    }
                    final View[] oldParts = cardParts(previous);
                    if (oldParts != null) {
                        final float stOut = ramp(t, 0.25f, .615f);
                        oldParts[2].setScaleX(1f - 0.6f * stOut * stOut);
                        oldParts[2].setScaleY(1f - 0.6f * stOut * stOut);
                        outTitle.update(oldParts[0], ramp(t,0.075f,0.341f),false);
                        outBody.update(oldParts[1], ramp(t,0.093f,0.362f),false);
                        oldParts[2].setAlpha(1f - stOut * stOut);
                        setBlur(oldParts[2], stOut * AndroidUtilities.dp(2.5f));
                    }
                    final View oldName = name(previous);
                    if (oldName != null) {
                        float no = ramp(t, OLD_NAME_FROM, OLD_NAME_TO);
                        final float nOut = no*no*(3f-2f*no);
                        oldName.setAlpha(1f - nOut);
                        oldName.setTranslationY(-AndroidUtilities.dp(9) * nOut);
                    }
                    if (t >= SWITCH_AT && !copying[0]) {
                        copying[0] = true;
                        final Bitmap bitmap = Bitmap.createBitmap(decor.getWidth(), decor.getHeight(), Bitmap.Config.ARGB_8888);
                        android.view.PixelCopy.request(LaunchActivity.instance.getWindow(), bitmap, result -> {
                            if (result == android.view.PixelCopy.SUCCESS) {
                                final ImageView c = new ImageView(decor.getContext());
                                c.setImageBitmap(bitmap);
                                c.setScaleType(ImageView.ScaleType.FIT_XY);
                                decor.addView(c, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
                                cover[0] = c;
                            }
                            next[0] = open.get();
                            // hidden before its first frame is drawn
                            final View[] parts = cardParts(next[0]);
                            if (parts != null) {
                                for (View v : parts) {
                                    v.setAlpha(0f);
                                }
                            }
                            if (name(next[0]) != null) {
                                name(next[0]).setAlpha(0f);
                            }
                            coverFrom[0] = Math.max(SWITCH_AT, ((SystemClock.uptimeMillis() - start[0]) / frameMs - settleFrames) / frames);
                            PromoDemoScript.log(PromoDemoScript.obj("event", "switchChat lines: switched", "at", coverFrom[0], "cover", cover[0] != null));
                        }, new android.os.Handler(android.os.Looper.getMainLooper()));
                    }
                } else {
                    // phase 2: the copy fades out, the next chat's name slides up and card elements unblur & spring in
                    if (cover[0] != null) {
                        final float ct = ramp(t, (float)coverFrom[0], COVER_TO);
                        cover[0].setAlpha(1f - ct*ct*(3f - 2f*ct));
                    }
                    final View[] parts = cardParts(next[0]);
                    if (parts != null) {
                        final float ti = ramp(t, NEW_TITLE_FROM, NEW_TITLE_TO);
                        final float tx = ramp(t, NEW_TEXT_FROM, NEW_TEXT_TO);
                        final float st = ramp(t, NEW_STICKER_FROM, NEW_STICKER_TO);
                        inTitle.update(parts[0],ti,true);
                        
                        inBody.update(parts[1],tx,true);
                        
                        float rise = Math.min(1f, st * 1.28f);
                        parts[2].setAlpha(rise*rise*(3f-2f*rise));
                        float rest = st - 1f;
                        final float sScale = 1f + .64f * rest * rest * (2.5f * rest + 1.5f);
                        parts[2].setScaleX(sScale);
                        parts[2].setScaleY(sScale);
                        setBlur(parts[2], (1f - rise) * AndroidUtilities.dp(3.25f));
                    }
                    final View nextName = name(next[0]);
                    if (nextName != null) {
                        final float nIn = ramp(t, NEW_NAME_FROM, NEW_NAME_TO);
                        nextName.setAlpha(nIn);
                        nextName.setTranslationY(AndroidUtilities.dp(9) * (1f - nIn));
                    }
                    if (t >= 1.0) {
                        inTitle.clear(); inBody.clear(); outTitle.clear(); outBody.clear();
                        if (cover[0] != null && cover[0].getParent() instanceof ViewGroup) {
                            ((ViewGroup) cover[0].getParent()).removeView(cover[0]);
                        }
                        if (parts != null) {
                            for (View v : parts) {
                                v.setAlpha(1f);
                                v.setScaleX(1f);
                                v.setScaleY(1f);
                                setBlur(v, 0f);
                            }
                        }
                        if (nextName != null) {
                            nextName.setAlpha(1f);
                            nextName.setTranslationY(0f);
                        }
                        if (previous != null) {
                            final ChatGreetingsView g = greetings(previous);
                            if (g != null) {
                                g.promoDemoWipe = -1f;
                            }
                            final View[] oldParts = cardParts(previous);
                            if (oldParts != null) {
                                for (View v : oldParts) {
                                    v.setScaleX(1f);
                                    v.setScaleY(1f);
                                    setBlur(v, 0f);
                                }
                            }
                            if (name(previous) != null) {
                                name(previous).setAlpha(1f);
                                name(previous).setTranslationY(0f);
                            }
                            previous.removeSelfFromStack();
                        }
                        PromoDemoScript.log(PromoDemoScript.obj("event", "switchChat lines done", "cardFound", parts != null));
                        return;
                    }
                }
                Choreographer.getInstance().postFrameCallback(tick[0]);
            };
            Choreographer.getInstance().postFrameCallback(tick[0]);
            return null;
        });
    }
}

package org.telegram.messenger.promodemo;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.ValueAnimator;
import android.graphics.BlurMaskFilter;
import android.graphics.Paint;
import android.text.Editable;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.style.CharacterStyle;
import android.text.style.UpdateAppearance;
import android.util.Log;
import android.widget.EditText;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.Emoji;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.ChatActivityEnterView;
import org.telegram.ui.Components.CubicBezierInterpolator;

import java.text.BreakIterator;
import java.util.ArrayList;

/**
 * The script's "type" beat, after the iOS {@code OfflineDemoRollInTextView}: the whole text is in the composer at once
 * (its layout is final from the first frame), every glyph invisible, and the glyphs roll in one after another,
 * {@code stagger} s apart: each rises from 0.6 line heights below its place while it fades in (first 60 % of the
 * {@value #DURATION_S} s) and sharpens from a 5 dp blur (first 80 %). A space takes its beat without a glyph. The
 * composer stays unfocused with no caret, so no keyboard and no suggestions appear (the emulator has a hardware
 * keyboard anyway). An emoji fades in but does not rise: the EditText draws replacement spans without the baseline
 * shift. Runs through one ValueAnimator, so the device's animator scale stretches it with the slow-motion take.
 */
public final class PromoDemoRollIn {

    private static final String TAG = PromoDemo.TAG;
    static final double DURATION_S = 0.42;

    private PromoDemoRollIn() {}

    // Measure the final line breaks once, but open each line only when its
    // first letters are entering. Keeping one Editable avoids reshaping the
    // end of every word on each tick and keeps the action button stable.
    private static final java.util.WeakHashMap<EditText, Reveal> active = new java.util.WeakHashMap<>();
    private static class Reveal {
        int firstHeight, lineCount = 1;
        double clock, glyph, step;
        Reveal(EditText field, double stagger, double duration) {
            firstHeight = field.getMeasuredHeight();
            step = stagger;
            glyph = duration;
        }
    }

    public static boolean growing(EditText field) {
        return PromoDemo.isEnabled() && field != null && active.containsKey(field);
    }

    /** The demonstration does not present an IME, so the field itself remains
     * unfocused. Paint its insertion bar on the same clock as the glyphs. */
    public static void drawCaret(EditText field, android.graphics.Canvas canvas, boolean local) {
        final android.text.Layout layout = field.getLayout();
        if (field.length() == 0 || layout == null || VisualClock.option("typingCaret", 0) == 0) return;
        int n = Math.min(field.length(), layout.getText().length());
        if (n == 0) return;
        final Reveal r = active.get(field);
        float shown = r == null || r.step <= .0001 ? n : Math.max(0f,Math.min(n,(float)((r.clock-.32*r.glyph)/r.step+1)));
        int i = Math.min(n, (int)shown);
        int next = Math.min(i+1,n);
        float a=layout.getPrimaryHorizontal(i);
        float b=layout.getPrimaryHorizontal(next);
        int line=layout.getLineForOffset(i);
        float x = a + (layout.getLineForOffset(next) == line ? b-a : 0) * (shown-i);
        float top = layout.getLineTop(line);
        float bottom = layout.getLineBottom(line);
        if (!local) { x += field.getCompoundPaddingLeft(); top += field.getPaddingTop(); bottom += field.getPaddingTop(); }
        final float radius = AndroidUtilities.density * .90f;
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(0xff299cef);
        if (r != null) p.setAlpha(Math.min(255,(int)(shown*255f)));
        canvas.drawRoundRect(x+radius*.4f,top,x+radius*2.4f,bottom,radius,radius,p);
    }

    private static float titleFlag = 1f;
    public static float titleFlagAlpha() { return titleFlag; }

    public static float progress(EditText field) {
        Reveal r = active.get(field);
        return r == null || r.glyph <= 0 ? 1f : (float)(r.clock / r.glyph);
    }

    public static int lines(EditText field, int fallback) {
        Reveal r = active.get(field);
        return r == null ? fallback : r.lineCount;
    }

    public static int height(EditText field, int full) {
        Reveal r = active.get(field);
        android.text.Layout l = field.getLayout();
        if (r == null || l == null || l.getLineCount() <= 1) return full;
        final int count = Math.min(l.getLineCount(), Math.max(1, field.getMaxLines()));
        final int first = Math.max(field.getPaddingTop()+field.getPaddingBottom()+l.getLineBottom(0), Math.min(r.firstHeight, full));
        if (first >= full || count <= 1) { r.lineCount=count; return full; }
        final double span = Math.max(.047, Math.min(.150, r.glyph * .60));
        float opened = 0;
        int visible = 1;
        for (int i=1;i<count;i++) {
            int c = l.getLineStart(i);
            int end = l.getLineEnd(i);
            while (c<end && Character.isWhitespace(l.getText().charAt(c))) ++c;
            double trigger = c * r.step - span * .45;
            float t = Math.max(0f,Math.min(1f,(float)((r.clock-trigger)/span)));
            opened += (t*t*(3f-2f*t)) * (l.getLineBottom(i)-l.getLineBottom(i-1));
            if (t > .14f) visible++;
        }
        r.lineCount = visible;
        return Math.min(full, first+Math.round((full-first)*opened/Math.max(1,l.getLineBottom(count-1)-l.getLineBottom(0))));
    }


    /** The composer never takes focus or shows a caret (on the UI thread). */
    static void quietComposer(ChatActivity chat) {
        final ChatActivityEnterView enter = chat != null ? chat.getChatActivityEnterView() : null;
        final EditText field = enter != null ? enter.getEditField() : null;
        if (field == null) {
            return;
        }
        if (!PromoDemoScript.noKeyboard()) {
            // animated_emoji (script "keyboard": true): the focus and the soft keyboard stay; only the caret goes; while
            // the emoji panel is up the text must not bring the soft keyboard back (it closes the panel)
            field.setShowSoftInputOnFocus(!enter.isPopupShowing());
            field.setCursorVisible(false);
            return;
        }
        field.setShowSoftInputOnFocus(false);
        field.setCursorVisible(false);
        field.clearFocus();
    }

    /** Sets the composer text and starts the roll-in (called on the script thread; returns at once). */
    static void type(String text, boolean rollIn, double staggerS, float ts) {
        type(null, text, rollIn, staggerS, DURATION_S, ts, false, false);
    }

    /**
     * The "type" beat into {@code target}: the composer (null, composer.input) or chatbots.field (business_bots: the
     * Chatbots screen's bot search field, set through its own text watcher, which starts the search). {@code glyphS} is
     * one glyph's roll-in duration.
     */
    static void type(String target, String text, boolean rollIn, double staggerS, double glyphS, float ts, boolean append, boolean filterOnce) {
        if (target != null && target.startsWith("todo.")) {
            typeTodo(target, text, rollIn, staggerS, glyphS, ts);
            return;
        }
        if ("chatbots.field".equals(target)) {
            PromoDemoScript.ui(() -> {
                final org.telegram.ui.Business.ChatbotsActivity bots = PromoDemoTargets.fragment() instanceof org.telegram.ui.Business.ChatbotsActivity
                        ? (org.telegram.ui.Business.ChatbotsActivity) PromoDemoTargets.fragment() : null;
                final EditText field = bots != null ? bots.promoDemoEditText() : null;
                if (field == null) {
                    throw new PromoDemoTargets.NotFound("type: no Chatbots screen (" + PromoDemoTargets.screen() + ")");
                }
                field.setShowSoftInputOnFocus(false);
                field.setCursorVisible(false);
                field.clearFocus();
                PromoDemoBotsStage2.fadeFieldHint(field); // stage 2 (DECISIONS 3): the placeholder fades over 100 ms instead of dropping in one frame
                field.setText(text);
                if (rollIn && field.getText() != null) {
                    rollIn(field, field.getText(), staggerS, glyphS, text, ts);
                }
                return null;
            });
            return;
        }
        typeComposer(text, rollIn, staggerS, glyphS, ts, append, filterOnce);
    }

    private static void typeComposer(String text, boolean rollIn, double staggerS, double glyphS, float ts, boolean append, boolean filterOnce) {
        final ChatActivity chat = PromoDemoTargets.chat();
        final ChatActivityEnterView enter = chat != null ? chat.getChatActivityEnterView() : null;
        if (enter == null || enter.getEditField() == null) {
            throw new PromoDemoTargets.NotFound("type: no composer on screen (" + PromoDemoTargets.screen() + ")");
        }
        if (!rollIn && staggerS > 0) {
            // quick_replies: plain typing — one character every `stagger` s through the field's own watcher (the "/"
            // panel filters as the name grows), appended to the field's text with params.append
            PromoDemoScript.ui(() -> {
                final EditText field = enter.getEditField();
                quietComposer(chat);
                final String prefix = append && field.getText() != null ? field.getText().toString() : "";
                final CharSequence full = withCustomEmoji(text, field.getPaint().getFontMetricsInt());
                final int n = full.length();
                if (filterOnce && (prefix + text).startsWith("/")) {
                    // quick_replies (stage 2, DECISIONS 40): the "/" panel filters once, on the whole name; the drag's
                    // scroll is held as the list's translation, so that one change collapses rows and glass together
                    final String name = (prefix + text).substring(1).toLowerCase(java.util.Locale.ROOT);
                    PromoDemoQuickReplies.commandPanelHoldQuery = name;
                    final org.telegram.ui.Components.MentionsContainerView panel = chat.promoDemoMentionContainer();
                    if (panel != null) {
                        panel.promoDemoHoldExpansion();
                    }
                    Log.i(TAG, "type: the \"/\" panel holds its rows until \"/" + name + "\" (filterOnce)");
                    // released 1 s of clip time after the last character at the latest (runOnUIThread runs on wall time)
                    AndroidUtilities.runOnUIThread(() -> {
                        if (name.equals(PromoDemoQuickReplies.commandPanelHoldQuery)) {
                            PromoDemoQuickReplies.commandPanelHoldQuery = null;
                            Log.w(TAG, "type: the \"/\" panel never got the query \"" + name + "\" (hold released)");
                            chat.promoDemoSearchMentions();
                        }
                    }, (long) ((n * staggerS + 1.0) * 1000 * ts));
                }
                final ValueAnimator a = ValueAnimator.ofFloat(0f, 1f);
                a.setDuration((long) Math.ceil(Math.max(1, n - 1) * staggerS * 1000));
                a.setInterpolator(t -> t);
                final int[] shown = {0};
                final Runnable step = () -> {
                    final int k = Math.min(n, 1 + (int) Math.floor(a.getAnimatedFraction() * Math.max(1, n - 1) + 1e-6));
                    if (k != shown[0]) {
                        shown[0] = k;
                        enter.setFieldText(prefix.isEmpty() ? full.subSequence(0, k) : android.text.TextUtils.concat(prefix, full.subSequence(0, k)), false);
                        field.setCursorVisible(false);
                        searchSlash(chat, prefix + text);
                    }
                };
                a.addUpdateListener(v -> step.run());
                a.addListener(new AnimatorListenerAdapter() {
                    @Override
                    public void onAnimationEnd(Animator animation) {
                        if (shown[0] != n) {
                            enter.setFieldText(prefix.isEmpty() ? full : android.text.TextUtils.concat(prefix, full), false);
                            searchSlash(chat, prefix + text);
                        }
                        field.setCursorVisible(false);
                    }
                });
                step.run();
                a.start();
                Log.i(TAG, "type: \"" + text + "\" plain, " + n + " characters over " + (Math.max(1, n - 1) * staggerS) + " s (x" + ts + ")");
                return null;
            });
            return;
        }
        PromoDemoScript.ui(() -> {
            final EditText field = enter.getEditField();
            quietComposer(chat);
            active.remove(field);
            if (rollIn && staggerS > 0 && (text.length() > 18 || VisualClock.option("typingCaret", 0) > 0)) {
                active.put(field, new Reveal(field, staggerS, glyphS));
            }
            enter.setFieldText(withCustomEmoji(text, field.getPaint().getFontMetricsInt()), false); // through the field's own text watcher: emoji spans, the send button
            searchSlash(chat, text);
            final Editable editable = field.getText();
            if (editable == null) {
                throw new PromoDemoTargets.NotFound("type: the composer has no editable text");
            }
            if (editable.getSpans(0, editable.length(), Emoji.EmojiSpan.class).length == 0) {
                Emoji.replaceEmoji(editable, field.getPaint().getFontMetricsInt(), false);
            }
            if (text.startsWith("Exploring the United Arab Emirates ")) {
                final int hi = android.text.TextUtils.indexOf(editable,'\n');
                if (hi > 0) editable.setSpan(new android.text.style.ScaleXSpan(.88f), 0, hi, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
            field.setCursorVisible(false);
            field.clearFocus();
            if (!rollIn) {
                return null;
            }
            if (growing(field)) {
                // Keep the insertion point after the draft. The view already
                // cancels scroll during the reveal and draws its own caret.
                field.setSelection(editable.length());
                field.scrollTo(0, 0);
            }
            rollIn(field, editable, staggerS, glyphS, text, ts);
            return null;
        });
    }

    /**
     * todo: the checklist composer's title (todo.title) or task n (todo.item[n], 0-based; the row after the last one is
     * added first, as "Add a Task" would, without the focus). The text may hold [🎂](tg://emoji?name=cake) links: the
     * profile's customEmoji as animated custom emoji (AnimatedEmojiSpan), the character kept under it.
     */
    private static void typeTodo(String target, String text, boolean rollIn, double staggerS, double glyphS, float ts) {
        final int index = target.startsWith("todo.item[") ? Integer.parseInt(target.substring(10, target.indexOf(']'))) : -1;
        if (index < 0 && !"todo.title".equals(target)) {
            throw new PromoDemoTargets.NotFound("type: unknown target '" + target + "' (todo.title, todo.item[n])");
        }
        EditText field = null;
        for (int attempt = 0; attempt < 60 && field == null; attempt++) {
            field = PromoDemoScript.ui(() -> {
                final ChatActivity chat = PromoDemoTargets.chat();
                final org.telegram.ui.Components.ChatAttachAlert alert = chat != null ? chat.chatAttachAlert : null;
                final org.telegram.ui.Components.ChatAttachAlertPollLayout todo = alert != null ? alert.promoDemoTodoLayout() : null;
                if (todo == null) {
                    throw new PromoDemoTargets.NotFound("type " + target + ": no checklist composer open (" + PromoDemoTargets.screen() + ")");
                }
                return index < 0 ? todo.promoDemoTitleField() : todo.promoDemoTaskField(index);
            });
            if (field == null) {
                android.os.SystemClock.sleep(8); // a new task row: laid out on the next frame
            }
        }
        if (field == null) {
            throw new PromoDemoTargets.NotFound("type " + target + ": the field was never laid out");
        }
        final EditText f = field;
        PromoDemoScript.ui(() -> {
            f.setShowSoftInputOnFocus(false);
            f.setCursorVisible(false);
            f.clearFocus();
            PromoDemoBotsStage2.fadeFieldHint(f);
            f.setText(withCustomEmoji(text, f.getPaint().getFontMetricsInt()));
            final Editable e = f.getText();
            if (e == null) {
                return null;
            }
            if (e.getSpans(0, e.length(), Emoji.EmojiSpan.class).length == 0) {
                Emoji.replaceEmoji(e, f.getPaint().getFontMetricsInt(), false);
            }
            if (rollIn) {
                rollIn(f, e, staggerS, glyphS, e.toString(), ts);
            }
            return null;
        });
    }

    /** [🎂](tg://emoji?name=cake) links → the character with an AnimatedEmojiSpan of the profile's customEmoji[name]. */
    private static CharSequence withCustomEmoji(String src, android.graphics.Paint.FontMetricsInt fm) {
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (seeder == null || !src.contains("](tg://emoji?name=")) {
            return src;
        }
        final ArrayList<org.telegram.tgnet.TLRPC.MessageEntity> entities = new ArrayList<>();
        final String plain = seeder.customEmojiText(src, entities);
        final android.text.SpannableStringBuilder sb = new android.text.SpannableStringBuilder(plain);
        for (org.telegram.tgnet.TLRPC.MessageEntity ent : entities) {
            if (ent instanceof org.telegram.tgnet.TLRPC.TL_messageEntityCustomEmoji) {
                final org.telegram.tgnet.TLRPC.TL_messageEntityCustomEmoji ce = (org.telegram.tgnet.TLRPC.TL_messageEntityCustomEmoji) ent;
                final org.telegram.ui.Components.AnimatedEmojiSpan span = ce.document != null
                        ? new org.telegram.ui.Components.AnimatedEmojiSpan(ce.document, fm)
                        : new org.telegram.ui.Components.AnimatedEmojiSpan(ce.document_id, fm);
                sb.setSpan(span, ce.offset, ce.offset + ce.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
        }
        return sb;
    }

    /** quick_replies: a "/" text set by the script opens the chat's "/" panel as typing would (see promoDemoSearchMentions). */
    private static void searchSlash(ChatActivity chat, String text) {
        if (chat != null && text != null && text.startsWith("/")) {
            chat.promoDemoSearchMentions();
        }
    }

    /** Every glyph of the field's text hidden, then rolled in one after another (on the UI thread). */
    private static void rollIn(EditText field, Editable editable, double staggerS, double glyphS, String text, float ts) {
        {
            final ArrayList<RollInSpan> spans = new ArrayList<>();
            final ArrayList<Double> starts = new ArrayList<>();
            final BreakIterator it = BreakIterator.getCharacterInstance();
            final String s = editable.toString();
            it.setText(s);
            int slot = 0;
            double last = 0;
            for (int start = it.first(), end = it.next(); end != BreakIterator.DONE; start = end, end = it.next()) {
                if (s.substring(start, end).trim().isEmpty()) {
                    slot++; // a space takes its beat, as a key press would
                    continue;
                }
                final RollInSpan span = new RollInSpan();
                editable.setSpan(span, start, end, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                spans.add(span);
                starts.add(slot * staggerS);
                last = slot * staggerS;
                slot++;
            }
            field.invalidate();
            if (spans.isEmpty()) {
                return;
            }
            final Reveal reveal = active.get(field);
            final boolean title = text.startsWith("Exploring the United Arab Emirates");
            if (title) titleFlag = 0f;
            final double total = last + glyphS;
            final ValueAnimator a = ValueAnimator.ofFloat(0f, 1f);
            a.setDuration((long) Math.ceil(total * 1000));
            a.setInterpolator(t -> t);
            a.addUpdateListener(v -> {
                final double elapsed = v.getAnimatedFraction() * total;
                if (reveal != null && reveal == active.get(field)) {
                    reveal.clock = elapsed;
                    if (title) titleFlag = easeInOut((float)((elapsed - 34 * staggerS) / (glyphS * .65)));
                    if (field.getLayout() != null && field.getLayout().getLineCount() > 1) {
                        field.requestLayout();
                        field.scrollTo(0, 0);
                    }
                }
                for (int i = 0; i < spans.size(); i++) {
                    spans.get(i).progress = (float) Math.max(0, Math.min(1, (elapsed - starts.get(i)) / glyphS));
                }
                field.invalidate();
            });
            a.addListener(new AnimatorListenerAdapter() {
                @Override
                public void onAnimationEnd(Animator animation) {
                    if (reveal != null && reveal == active.get(field)) {
                        if (title) titleFlag = 1f;
                        if (VisualClock.option("typingCaret", 0)>0 && field.getText() != null)
                            field.setSelection(field.getText().length());
                        active.remove(field);
                        field.requestLayout();
                    }
                    final Editable e = field.getText();
                    if (e != null) {
                        for (RollInSpan span : spans) {
                            e.removeSpan(span);
                        }
                    }
                    field.invalidate();
                }
            });
            a.start();
            Log.i(TAG, "type: \"" + text + "\" rolling in, " + spans.size() + " glyphs over " + total + " s (x" + ts + ")");
        }
    }

    private static float easeInOut(float t) {
        t = Math.max(0f, Math.min(1f, t));
        return t < 0.5f ? 2f * t * t : 1f - (float) Math.pow(-2f * t + 2f, 2) / 2f;
    }

    /** One glyph of the roll-in: alpha, rise and blur from its progress (0 = not yet, 1 = in place). */
    public static final class RollInSpan extends CharacterStyle implements UpdateAppearance {
        public float progress;

        @Override
        public void updateDrawState(TextPaint tp) {
            final float p = Math.max(0f, Math.min(1f, progress));
            final float alpha = easeInOut(p / 0.65f);
            tp.setAlpha(Math.round(tp.getAlpha() * alpha));
            final Paint.FontMetrics fm = tp.getFontMetrics();
            final float lineHeight = fm.descent - fm.ascent;
            final float rise = CubicBezierInterpolator.EASE_OUT_QUINT.getInterpolation(p);
            tp.baselineShift += Math.round((1f - rise) * 0.37f * lineHeight);
            final float blur = (1f - easeInOut(p / 0.77f)) * AndroidUtilities.density * 1.9f;
            if (p > .025f && blur > 0.72f) {
                tp.setMaskFilter(new BlurMaskFilter(blur, BlurMaskFilter.Blur.NORMAL));
            }
        }
    }
}

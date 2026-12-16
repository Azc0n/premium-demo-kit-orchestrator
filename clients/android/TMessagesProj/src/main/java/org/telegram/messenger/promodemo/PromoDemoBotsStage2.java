package org.telegram.messenger.promodemo;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.ValueAnimator;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.BitmapDrawable;
import android.text.TextUtils;
import android.util.Log;
import android.view.ViewGroup;
import android.view.animation.LinearInterpolator;
import android.widget.EditText;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;

/**
 * The business_bots clip, stage 2 (pipeline/review-2026-11-09/DECISIONS.md rows 39, 3, 8, 10). Everything here is read
 * from the profile's {@code "bots"} section, so a profile without that section (every other clip) keeps the product's
 * behaviour, and nothing runs outside {@link PromoDemo#isEnabled()}:
 *
 * <ul>
 *   <li>{@code "searchDelay": 0.067} — clip seconds between the typed link and contacts.search on the Chatbots screen
 *   (ChatbotsActivity.scheduleSearch; the product's debounce is 800 ms of real time = 0.16 s of a 5x take). Absent =
 *   the product's 800 ms.</li>
 *   <li>{@code "searchPlaceholder": false} — the Chatbots screen never lists its 58 dp loading cell (the spinner over
 *   the "Chatbot not found" label, ChatbotsActivity.fillItems): the found bot's row is inserted straight under the
 *   field by the list's own add animation (350 ms, ease-out quint). Default true = the product's cell.</li>
 *   <li>{@code "selectDelay": 0.5} — clip seconds: a tap on a found bot's row selects the bot that much later
 *   (ChatbotsActivity.onClick). The storyboard pushes the chat 2 frames after the tap, so the screen's own answer to
 *   the tap (the field replaced by the selected-bot row, Save) would show for a few frames as two half-faded
 *   "Flower Bot" rows beside the chat sliding in; delayed past the push it happens under the chat. Default 0 = at
 *   once, as the product.</li>
 *   <li>{@code "headerAttach": false} — the chat header's ⋮ never grows its mini paperclip while the composer holds
 *   text (ComposeDrawable.setIconVisible; 13.2 moves "attach" into that button). Default true = the product's.</li>
 *   <li>{@code "hintFade": false} / {@code "hintFadeLag": 0} — the Chatbots field's placeholder fades over 100 ms of
 *   clip time, starting hintFadeLag frames after the type beat (default 2, the composer's default; the clip's profile
 *   sets 0 because its glyphs roll in over 0.22 s, not 0.42) and staying over the first glyphs, as the composer's
 *   does (DECISIONS row 3); hintFade false = the product's one-frame drop.</li>
 * </ul>
 */
public final class PromoDemoBotsStage2 {
    private static final String TAG = PromoDemo.TAG;

    private PromoDemoBotsStage2() {
    }

    /** The profile's "bots" section, or null (no demo, no profile, another clip). */
    private static JSONObject bots() {
        if (!PromoDemo.isEnabled()) {
            return null;
        }
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONObject("bots") : null;
    }

    /** ChatbotsActivity.scheduleSearch: the search debounce in real ms ({@code productMs} unless "searchDelay" is set). */
    public static long searchDelayMs(long productMs) {
        final JSONObject b = bots();
        if (b == null || !b.has("searchDelay")) {
            return productMs;
        }
        return Math.max(0L, PromoDemo.scaledDuration(Math.round(b.optDouble("searchDelay", 0) * 1000)));
    }

    /** ChatbotsActivity.fillItems: true = the loading / "Chatbot not found" cell is never listed. */
    public static boolean noSearchPlaceholder() {
        final JSONObject b = bots();
        return b != null && !b.optBoolean("searchPlaceholder", true);
    }

    /**
     * ChatbotsActivity.onClick (a found bot's row): with "selectDelay" the selection runs that many clip seconds later
     * and true is returned (the caller returns); false = select now, as the product.
     */
    public static boolean deferSelect(Runnable select) {
        final JSONObject b = bots();
        final long ms = b != null ? PromoDemo.scaledDuration(Math.round(b.optDouble("selectDelay", 0) * 1000)) : 0L;
        if (ms <= 0 || select == null) {
            return false;
        }
        AndroidUtilities.runOnUIThread(select, ms);
        Log.i(TAG, "chatbots: the tapped bot is selected in " + ms + " ms");
        return true;
    }

    /** ComposeDrawable.setIconVisible: true = the chat header's ⋮ keeps its plain three dots (no mini paperclip). */
    public static boolean noHeaderAttach() {
        final JSONObject b = bots();
        return b != null && !b.optBoolean("headerAttach", true);
    }

    /**
     * PromoDemoRollIn's type beat into chatbots.field, on the UI thread, right BEFORE the text is set: the field as it
     * is drawn now (a transparent view with only its placeholder) is kept as a bitmap in the overlay of the field's
     * parent, exactly over the field, and fades out over 100 clip ms starting "hintFadeLag" frames later (ValueAnimator:
     * the device's animator scale stretches both with the slow-motion take). The field itself drops its native hint the
     * moment it gets the text, as in the product; the typed glyphs roll in under the fading copy.
     */
    static void fadeFieldHint(final EditText field) {
        final JSONObject b = bots();
        if (b == null || !b.optBoolean("hintFade", true) || field == null || field.length() != 0 || TextUtils.isEmpty(field.getHint())
                || field.getWidth() <= 0 || field.getHeight() <= 0 || !(field.getParent() instanceof ViewGroup)) {
            return;
        }
        final ViewGroup parent = (ViewGroup) field.getParent();
        final Bitmap shot;
        try {
            shot = Bitmap.createBitmap(field.getWidth(), field.getHeight(), Bitmap.Config.ARGB_8888);
            field.draw(new Canvas(shot));
        } catch (Throwable e) {
            Log.w(TAG, "chatbots.field: no placeholder snapshot, the hint drops as in the product", e);
            return;
        }
        final BitmapDrawable hint = new BitmapDrawable(field.getResources(), shot);
        hint.setBounds(field.getLeft(), field.getTop(), field.getRight(), field.getBottom());
        parent.getOverlay().add(hint);
        final double lagFrames = Math.max(0, b.optDouble("hintFadeLag", 2));
        final ValueAnimator a = ValueAnimator.ofInt(255, 0);
        a.setStartDelay(Math.round(lagFrames * 1000.0 / 60.0));
        a.setDuration(100);
        a.setInterpolator(new LinearInterpolator());
        a.addUpdateListener(v -> {
            hint.setAlpha((Integer) v.getAnimatedValue());
            parent.invalidate();
        });
        a.addListener(new AnimatorListenerAdapter() {
            @Override
            public void onAnimationEnd(Animator animation) {
                parent.getOverlay().remove(hint);
                parent.invalidate();
            }
        });
        a.start();
        Log.i(TAG, "chatbots.field: the placeholder fades over 100 ms, " + lagFrames + " frames after the beat");
    }
}

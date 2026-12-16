package org.telegram.messenger.promodemo;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.ValueAnimator;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.view.View;
import android.view.animation.LinearInterpolator;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.Components.Text;

import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.Random;

/**
 * wallpapers (stage 2, DECISIONS 56 / 14): the lock on the wallpaper preview's "Apply for Me and &lt;name&gt;" and its
 * unlock, the Premium beat of the old clip (old Android f486-f556). A Premium account gets the label without the lock
 * (ThemePreviewActivity puts the msg_mini_lock3 span into the text only when the user is not premium), so in demo mode
 * the button draws the product's lock glyph itself, where the non-premium layout puts it — a 16 dp box and a space left
 * of the label, the group centred — until the script's {@code unlockApply} plays: the shackle lifts and swings open,
 * the lock turns to dust drifting left and fading, the label slides to the centre (the premium layout).
 * <p>
 * Profile {@code "wallpaperUnlock": {"lock": true}} turns it on; every new preview starts locked. Command params (clip
 * ms; defaults = the old clip, frames counted from the unlock's start): {@code shackleMs} 100 (f0-f6), {@code dustAtMs}
 * 433 (f26), {@code dustMs} 467 (f26-f54), {@code slideAtMs} 533 (f32), {@code slideMs} 367 (f32-f54). The old clip's
 * light sweep and bold flash were post-production and are not drawn. ThemePreviewActivity.BlurButton.onDraw calls
 * {@link #drawLock} for applyButton2 just before it draws its label.
 */
public final class PromoDemoWallpaperUnlock {

    private PromoDemoWallpaperUnlock() {
    }

    // the glyph in its 16 x 16 dp box, measured from res/drawable-xxhdpi/msg_mini_lock3.webp (48 px at 3 px/dp)
    private static final float BOX_DP = 16f;
    private static final float BODY_L = 3f, BODY_T = 7f, BODY_R = 13f, BODY_B = 13.67f, BODY_RADIUS = 1.33f;
    private static final float SHACKLE_CX = 8f, SHACKLE_CY = 4.83f, SHACKLE_R = 2.67f, SHACKLE_W = 1.67f, SHACKLE_LEG = 7.6f;
    // the open pose: the shackle lifted and turned about its left leg (its right leg leaves the body)
    private static final float OPEN_LIFT = 1.6f, OPEN_ANGLE = -22f;

    private static WeakReference<View> button;
    /** Clip ms into the unlock; -1 = locked. */
    private static float elapsedMs = -1f;
    private static boolean unlocked;
    private static ValueAnimator animator;
    private static float shackleMs = 100f, dustAtMs = 433f, dustMs = 467f, slideAtMs = 533f, slideMs = 367f;
    /** Per grain: x, y (dp in the box), vx, vy (dp over the dust), delay (share of the dust), radius (dp). */
    private static float[] grains;

    private static final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private static final Paint stroke = new Paint(Paint.ANTI_ALIAS_FLAG);
    private static final Path shacklePath = new Path();
    private static final RectF rect = new RectF();

    /** Profile {@code "wallpaperUnlock": {"lock": true}} in demo mode. */
    public static boolean enabled() {
        if (!PromoDemo.isEnabled()) {
            return false;
        }
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final JSONObject cfg = profile != null && profile.raw != null ? profile.raw.optJSONObject("wallpaperUnlock") : null;
        return cfg != null && cfg.optBoolean("lock", false);
    }

    /**
     * Draws the lock (closed, opening or as dust) left of the label of "Apply for Me and …" and returns how far the
     * label stands right of its centred (premium) place: (16 dp + a space) / 2 while locked, 0 once unlocked or when
     * the demo is off. On the UI thread, from the button's onDraw.
     *
     * @param view the button (ThemePreviewActivity.applyButton2)
     * @param text its label (drawn centred at {@code cy} right after this call)
     * @param cy   the label's vertical centre in the button
     */
    public static float drawLock(View view, Canvas canvas, Text text, float cy) {
        if (view == null || canvas == null || text == null || !enabled()) {
            return 0f;
        }
        final View current = button != null ? button.get() : null;
        if (current != view) {
            // a new preview's button: locked again
            cancel();
            button = new WeakReference<>(view);
            elapsedMs = -1f;
            unlocked = false;
            grains = null;
        }
        if (unlocked) {
            return 0f;
        }
        final float density = AndroidUtilities.density;
        final float box = BOX_DP * density;
        final float space = text.paint.measureText(" ");
        final float full = (box + space) / 2f;
        final float e = Math.max(0f, elapsedMs);
        final float shift = elapsedMs < 0 ? full : full * (1f - CubicBezierInterpolator.EASE_BOTH.getInterpolation(clamp01((e - slideAtMs) / slideMs)));
        final float labelLeft = (view.getWidth() - text.getWidth()) / 2f + shift;
        final float boxLeft = labelLeft - space - box;
        final float boxTop = cy - box / 2f;
        if (elapsedMs < 0 || e < dustAtMs) {
            final float open = elapsedMs < 0 ? 0f : CubicBezierInterpolator.EASE_OUT.getInterpolation(clamp01(e / shackleMs));
            canvas.save();
            canvas.translate(boxLeft, boxTop);
            drawGlyph(canvas, open, density);
            canvas.restore();
        } else {
            drawDust(canvas, boxLeft, boxTop, clamp01((e - dustAtMs) / dustMs), density);
        }
        return shift;
    }

    /** Command {@code unlockApply}: plays the unlock on the open preview's "Apply for Me and …". On the UI thread. */
    static String start(JSONObject params) {
        if (!enabled()) {
            throw new PromoDemoTargets.NotFound("unlockApply: the profile has no \"wallpaperUnlock\": {\"lock\": true}");
        }
        final org.telegram.ui.ThemePreviewActivity preview = org.telegram.ui.ThemePreviewActivity.promoDemoCurrent != null
                ? org.telegram.ui.ThemePreviewActivity.promoDemoCurrent.get() : null;
        final View view = preview != null ? preview.promoDemoApply(true) : null;
        if (view == null || !view.isAttachedToWindow()) {
            throw new PromoDemoTargets.NotFound("unlockApply: no wallpaper preview with \"Apply for Me and …\" on screen");
        }
        if (params != null) {
            shackleMs = (float) params.optDouble("shackleMs", shackleMs);
            dustAtMs = (float) params.optDouble("dustAtMs", dustAtMs);
            dustMs = Math.max(1f, (float) params.optDouble("dustMs", dustMs));
            slideAtMs = (float) params.optDouble("slideAtMs", slideAtMs);
            slideMs = Math.max(1f, (float) params.optDouble("slideMs", slideMs));
        }
        cancel();
        button = new WeakReference<>(view);
        unlocked = false;
        grains = null;
        elapsedMs = 0f;
        final float total = Math.max(dustAtMs + dustMs, slideAtMs + slideMs);
        final ValueAnimator a = ValueAnimator.ofFloat(0f, total);
        a.setDuration((long) total); // clip ms: the take's animator duration scale slows it with everything else
        a.setInterpolator(new LinearInterpolator());
        a.addUpdateListener(v -> {
            elapsedMs = (float) v.getAnimatedValue();
            view.invalidate();
        });
        a.addListener(new AnimatorListenerAdapter() {
            @Override
            public void onAnimationEnd(Animator animation) {
                if (animator != animation) {
                    return; // cancelled
                }
                animator = null;
                elapsedMs = total;
                unlocked = true;
                view.invalidate();
            }
        });
        animator = a;
        a.start();
        view.invalidate();
        return "unlock " + Math.round(total) + " ms, dust from " + Math.round(dustAtMs) + " ms";
    }

    private static void cancel() {
        final ValueAnimator a = animator;
        animator = null;
        if (a != null) {
            a.cancel();
        }
    }

    /** The glyph in its box at the canvas origin; open 0 = closed, 1 = the shackle fully open. */
    private static void drawGlyph(Canvas canvas, float open, float density) {
        fill.setStyle(Paint.Style.FILL);
        fill.setColor(Color.WHITE);
        rect.set(BODY_L * density, BODY_T * density, BODY_R * density, BODY_B * density);
        canvas.drawRoundRect(rect, BODY_RADIUS * density, BODY_RADIUS * density, fill);
        stroke.setStyle(Paint.Style.STROKE);
        stroke.setStrokeCap(Paint.Cap.BUTT);
        stroke.setStrokeWidth(SHACKLE_W * density);
        stroke.setColor(Color.WHITE);
        final float left = (SHACKLE_CX - SHACKLE_R) * density, right = (SHACKLE_CX + SHACKLE_R) * density;
        shacklePath.rewind();
        shacklePath.moveTo(left, SHACKLE_LEG * density);
        shacklePath.lineTo(left, SHACKLE_CY * density);
        rect.set(left, (SHACKLE_CY - SHACKLE_R) * density, right, (SHACKLE_CY + SHACKLE_R) * density);
        shacklePath.arcTo(rect, 180f, 180f, false);
        shacklePath.lineTo(right, SHACKLE_LEG * density);
        canvas.save();
        canvas.translate(0f, -OPEN_LIFT * density * open);
        canvas.rotate(OPEN_ANGLE * open, left, SHACKLE_LEG * density);
        canvas.drawPath(shacklePath, stroke);
        canvas.restore();
    }

    /** u = 0…1 through the dust: the open glyph's grains drift left and fade, each starting after its own delay. */
    private static void drawDust(Canvas canvas, float boxLeft, float boxTop, float u, float density) {
        if (grains == null) {
            grains = buildGrains(density);
        }
        fill.setStyle(Paint.Style.FILL);
        fill.setColor(Color.WHITE);
        for (int i = 0; i + 5 < grains.length; i += 6) {
            final float delay = grains[i + 4];
            final float t = clamp01((u - delay) / (1f - delay));
            if (t >= 1f) {
                continue;
            }
            final float ease = 1f - (1f - t) * (1f - t);
            final float x = boxLeft + (grains[i] + grains[i + 2] * ease) * density;
            final float y = boxTop + (grains[i + 1] + grains[i + 3] * ease) * density;
            fill.setAlpha((int) (255 * Math.pow(1f - t, 1.5)));
            canvas.drawCircle(x, y, grains[i + 5] * density, fill);
        }
        fill.setAlpha(255);
    }

    /** The open glyph sampled every 2/3 dp (2 px at 3 px/dp); a fixed seed: every take and language is the same. */
    private static float[] buildGrains(float density) {
        final int size = (int) Math.ceil(BOX_DP * density);
        final Bitmap mask = Bitmap.createBitmap(size, size, Bitmap.Config.ALPHA_8);
        drawGlyph(new Canvas(mask), 1f, density);
        final int step = Math.max(1, Math.round(density * 2f / 3f));
        final Random random = new Random(56);
        final ArrayList<float[]> list = new ArrayList<>();
        for (int y = 0; y < size; y += step) {
            for (int x = 0; x < size; x += step) {
                if (Color.alpha(mask.getPixel(x, y)) > 128) {
                    list.add(new float[]{x / density, y / density,
                            -(8f + 28f * random.nextFloat()), -14f + 24f * random.nextFloat(),
                            0.3f * random.nextFloat(), 0.45f + 0.35f * random.nextFloat()});
                }
            }
        }
        mask.recycle();
        final float[] out = new float[list.size() * 6];
        for (int i = 0; i < list.size(); i++) {
            System.arraycopy(list.get(i), 0, out, i * 6, 6);
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "unlockApply grains", "count", list.size()));
        return out;
    }

    private static float clamp01(float v) {
        return v < 0f ? 0f : (v > 1f ? 1f : v);
    }
}

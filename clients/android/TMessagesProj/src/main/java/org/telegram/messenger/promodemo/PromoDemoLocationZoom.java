package org.telegram.messenger.promodemo;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.AnimatorSet;
import android.animation.ValueAnimator;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.os.SystemClock;
import android.util.Log;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewTreeObserver;
import android.view.animation.Interpolator;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.INavigationLayout;
import org.telegram.ui.Business.ProfileLocationCell;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.LocationActivity;

import java.util.List;

/**
 * The business_location clip's zoom transition (stage 2, DECISIONS 26), script key {@code "zoomTransition"}: the
 * Location screen opened from a profile's location row grows out of the row's 44 dp map thumbnail and, on Back,
 * shrinks back into it, while the profile under it dims — the old clip's After Effects move, now made by the app.
 *
 * <p>Measured on {@code premium_promo_videos/android/business_location.mp4} (frames 30-50 and 150-169; the card's
 * left / top edges and the pin, tracked per frame): one progress {@code p} drives everything, 20 frames (333 ms) on
 * cubic-bezier(0.35, 0.05, 0, 1) (rmse 0.004 against the track), the same forward curve for the way back;
 * <ul>
 * <li>the card's rectangle goes linearly in {@code p} from the thumbnail's to the window's (left 0, top 0, the
 * screen's width, bottom = the clip window's bottom line), its corner radius from the thumbnail's 4 dp to 0, no
 * shadow;</li>
 * <li>inside the card the whole Location screen is drawn scaled by {@code lerp(fromScale, 1, p)} about the map's
 * camera point (the pin's tip), and that point travels linearly from the thumbnail's centre to its own place;</li>
 * <li>the profile under the card is covered by black at {@code dim * p} (0.295 at the end);</li>
 * <li>the thumbnail's own picture lies over the card and is gone by {@code p = thumbFade} (two frames of the way in,
 * the last six of the way back).</li>
 * </ul>
 *
 * <p>How: {@link LocationActivity#onCustomTransitionAnimation} hands the layout this class's animator instead of the
 * product's fade (or the demo's slide), and {@code ActionBarLayout.drawChild} asks {@link #beforeDrawChild} /
 * {@link #afterDrawChild} around the Location screen's container: the scrim, a rounded clip and a canvas transform —
 * no view property is touched, so the screen lays out, captures its glass and reports positions as if it stood
 * still. Without the script key, outside the demo, or when the screen under it has no location row, {@link #start}
 * returns null and the layout runs its own transition.
 */
public final class PromoDemoLocationZoom {

    private static final String TAG = PromoDemo.TAG;

    /** The script's "zoomTransition" object. */
    private static final class Config {
        /** Clip ms (the animator duration scale stretches it in a slow-motion take). */
        long durationMs = 333;
        Interpolator curve = new CubicBezierInterpolator(0.35, 0.05, 0.0, 1.0);
        /** Black over the profile at the end of the way in. */
        float dim = 0.295f;
        /** The Location screen's scale inside the thumbnail-sized card (thumbnail px per screen px of the same map). */
        float fromScale = 0.2f;
        /** The card's bottom edge ends at this line, dp from the window's top (the clip's window); <= 0 = the layout's bottom. */
        float windowBottomDp = 603f;
        /** The thumbnail's picture over the card is transparent from this progress on. */
        float thumbFade = 0.06f;
    }

    /** One transition; UI thread only. */
    private static final class Run {
        Config c;
        LocationActivity screen;
        ViewGroup layout;
        INavigationLayout nav;
        ProfileLocationCell cell;
        Bitmap thumb;
        Runnable callback;
        boolean open;
        AnimatorSet set;
        boolean finished;
        /** 0 = the thumbnail, 1 = the whole screen. */
        float progress;
        /** The thumbnail in the layout's coordinates. */
        final RectF from = new RectF();
        float fromRadius;
        /** The map's camera point (the pin's tip) of the Location screen in the layout's coordinates. */
        final float[] pin = new float[2];
        boolean pinKnown;
        // the frame being drawn (beforeDrawChild -> afterDrawChild)
        float scale, ax, ay;
        int save;
    }

    private static volatile Config config;
    private static Run run;
    private static Run drawing;

    private static final Paint SCRIM = new Paint();
    private static final Paint THUMB = new Paint(Paint.FILTER_BITMAP_FLAG | Paint.ANTI_ALIAS_FLAG);
    private static final Path PATH = new Path();
    private static final RectF RECT = new RectF();
    private static final int[] LOC = new int[2];
    private static final int[] LOC2 = new int[2];

    private PromoDemoLocationZoom() {
    }

    /** From {@code PromoDemoScript.load}: the script's "zoomTransition" object; null = no zoom (the layout's own transition). */
    static void configure(JSONObject o) {
        if (o == null) {
            config = null;
            return;
        }
        final Config c = new Config();
        c.durationMs = Math.max(1L, Math.round(o.optDouble("duration", 0.333) * 1000.0));
        final JSONArray b = o.optJSONArray("curve");
        if (b != null && b.length() == 4) {
            c.curve = new CubicBezierInterpolator(b.optDouble(0), b.optDouble(1), b.optDouble(2), b.optDouble(3));
        }
        c.dim = clamp01((float) o.optDouble("dim", 0.295));
        c.fromScale = Math.max(0.02f, Math.min(1f, (float) o.optDouble("fromScale", 0.2)));
        c.windowBottomDp = (float) o.optDouble("windowBottom", 603);
        c.thumbFade = (float) o.optDouble("thumbFade", 0.06);
        config = c;
    }

    /**
     * {@code LocationActivity.onCustomTransitionAnimation}: the animator of the way in ({@code open}) or back, started
     * by this class at the layout's next draw; {@code callback} (the layout's end of transition) runs when it ends.
     * Null = not this clip's case, the layout animates by itself.
     */
    public static AnimatorSet start(LocationActivity screen, boolean open, Runnable callback) {
        final Config c = config;
        if (!PromoDemo.isEnabled() || c == null || screen == null || callback == null || screen.fragmentView == null) {
            return null;
        }
        try {
            final INavigationLayout nav = screen.getParentLayout();
            if (nav == null) {
                return null;
            }
            final List<BaseFragment> stack = nav.getFragmentStack();
            final int index = stack != null ? stack.indexOf(screen) : -1;
            if (index < 1) {
                return null;
            }
            final BaseFragment under = stack.get(index - 1);
            final Bitmap thumb = PromoDemoBusinessHours.mapSnapshot();
            if (under == null || under.fragmentView == null || thumb == null) {
                return null;
            }
            final Run r = new Run();
            r.c = c;
            r.screen = screen;
            r.nav = nav;
            r.layout = nav.getView();
            r.cell = findCell(under.fragmentView);
            r.thumb = thumb;
            r.callback = callback;
            r.open = open;
            r.fromRadius = AndroidUtilities.dp(4); // ProfileLocationCell: imageReceiver.setRoundRadius(dp(4))
            r.progress = open ? 0f : 1f;
            if (!thumbRect(r)) {
                return null; // no location row under this screen (opened from a chat, a search...)
            }
            final Bitmap map = PromoDemoBusinessHours.mapImage();
            if (map != null && !map.hasMipMap()) {
                map.setHasMipMap(true); // the map is drawn at 0.2-0.5 of its size in the first frames: no shimmer
            }

            final ValueAnimator value = ValueAnimator.ofFloat(0f, 1f);
            value.setDuration(c.durationMs);
            value.setInterpolator(c.curve);
            value.addUpdateListener(a -> {
                if (run != r || r.finished) {
                    return;
                }
                final float v = (Float) a.getAnimatedValue();
                r.progress = r.open ? v : 1f - v;
                r.layout.invalidate();
            });
            final AnimatorSet set = new AnimatorSet();
            set.play(value);
            set.addListener(new AnimatorListenerAdapter() {
                @Override
                public void onAnimationEnd(Animator animation) {
                    finish(r, true);
                }
            });
            r.set = set;

            if (run != null) {
                finish(run, false); // never expected: a transition that did not end
            }
            run = r;

            // The animator starts with a frame the layout draws, so a slow first layout of the new screen costs no
            // progress; on the way in one more frame lets LocationActivity's posted list offset (the sheet's place) land.
            final int wait = open ? 2 : 1;
            final ViewGroup layout = r.layout;
            layout.getViewTreeObserver().addOnPreDrawListener(new ViewTreeObserver.OnPreDrawListener() {
                private int frames;

                @Override
                public boolean onPreDraw() {
                    if (run != r || r.finished) {
                        layout.getViewTreeObserver().removeOnPreDrawListener(this);
                        return true;
                    }
                    if (++frames < wait) {
                        layout.invalidate();
                        return true;
                    }
                    layout.getViewTreeObserver().removeOnPreDrawListener(this);
                    if (!r.nav.isTransitionAnimationInProgress()) {
                        finish(r, false); // the layout gave the transition up meanwhile
                        return true;
                    }
                    log(r, "start");
                    r.set.start();
                    return true;
                }
            });
            layout.invalidate();
            return set;
        } catch (Throwable e) {
            Log.e(TAG, "zoomTransition", e);
            run = null;
            return null;
        }
    }

    /**
     * {@code ActionBarLayout.drawChild}, right before {@code super.drawChild}: for the Location screen's container
     * during a transition it draws the scrim over what is under it, clips to the card and scales the canvas. True =
     * call {@link #afterDrawChild} right after {@code super.drawChild}.
     */
    public static boolean beforeDrawChild(ViewGroup layout, Canvas canvas, View child) {
        final Run r = run;
        if (r == null || r.finished || layout != r.layout) {
            return false;
        }
        final View content = r.screen.fragmentView;
        if (content == null || child != content.getParent()) {
            return false;
        }
        final float p = r.progress;
        if (p >= 1f) {
            return false; // the whole screen, as the app draws it
        }
        thumbRect(r); // follows the row; keeps the last rectangle when the row cannot be measured
        layout.getLocationInWindow(LOC2);
        if (r.screen.promoDemoPinInWindow(r.pin)) {
            r.pin[0] -= LOC2[0];
            r.pin[1] -= LOC2[1];
            r.pinKnown = true;
        } else if (!r.pinKnown) {
            r.pin[0] = layout.getWidth() / 2f;
            r.pin[1] = layout.getHeight() / 4f;
        }
        final float w = layout.getWidth(), h = layout.getHeight();
        if (r.c.dim > 0f && p > 0f) {
            SCRIM.setColor(Color.argb(Math.round(255 * r.c.dim * p), 0, 0, 0));
            canvas.drawRect(0, 0, w, h, SCRIM);
        }
        final float bottom = r.c.windowBottomDp > 0 ? Math.min(h, AndroidUtilities.dp(r.c.windowBottomDp) - LOC2[1]) : h;
        RECT.set(mix(r.from.left, 0f, p), mix(r.from.top, 0f, p), mix(r.from.right, w, p), mix(r.from.bottom, bottom, p));
        final float radius = mix(r.fromRadius, 0f, p);
        PATH.rewind();
        PATH.addRoundRect(RECT, radius, radius, Path.Direction.CW);
        r.save = canvas.save();
        canvas.clipPath(PATH);
        r.scale = mix(r.c.fromScale, 1f, p);
        r.ax = mix(r.from.centerX(), r.pin[0], p);
        r.ay = mix(r.from.centerY(), r.pin[1], p);
        canvas.save();
        canvas.translate(r.ax - r.pin[0] * r.scale, r.ay - r.pin[1] * r.scale);
        canvas.scale(r.scale, r.scale);
        drawing = r;
        return true;
    }

    /** After {@code super.drawChild} when {@link #beforeDrawChild} returned true: the thumbnail's picture over the card, the canvas restored. */
    public static void afterDrawChild(Canvas canvas) {
        final Run r = drawing;
        drawing = null;
        if (r == null) {
            return;
        }
        canvas.restore(); // the screen's transform; the card's clip stays
        final float alpha = r.c.thumbFade > 0f ? clamp01(1f - r.progress / r.c.thumbFade) : (r.progress <= 0f ? 1f : 0f);
        if (alpha > 0f && r.thumb != null && !r.thumb.isRecycled()) {
            // the picture grows with the screen about the same point, so its map stays on the map under it
            final float k = r.scale / r.c.fromScale;
            final float halfW = r.from.width() / 2f * k, halfH = r.from.height() / 2f * k;
            RECT.set(r.ax - halfW, r.ay - halfH, r.ax + halfW, r.ay + halfH);
            THUMB.setAlpha(Math.round(255 * alpha));
            canvas.drawBitmap(r.thumb, null, RECT, THUMB);
        }
        canvas.restoreToCount(r.save);
    }

    private static void finish(Run r, boolean runCallback) {
        if (r.finished) {
            return;
        }
        r.finished = true;
        if (run == r) {
            run = null;
        }
        r.layout.invalidate();
        log(r, "end");
        if (runCallback) {
            r.callback.run();
        }
    }

    /** The row's thumbnail in the layout's coordinates into {@code r.from}; false = the row is not there or not laid out. */
    private static boolean thumbRect(Run r) {
        final ProfileLocationCell cell = r.cell;
        if (cell == null || !cell.isAttachedToWindow() || cell.getWidth() <= 0 || cell.getHeight() <= 0) {
            return false;
        }
        final float[] c = cell.promoDemoThumbCenter();
        cell.getLocationInWindow(LOC);
        r.layout.getLocationInWindow(LOC2);
        final float cx = LOC[0] - LOC2[0] + c[0], cy = LOC[1] - LOC2[1] + c[1], half = AndroidUtilities.dp(22);
        r.from.set(cx - half, cy - half, cx + half, cy + half);
        return true;
    }

    private static ProfileLocationCell findCell(View v) {
        if (v instanceof ProfileLocationCell) {
            return v.isAttachedToWindow() && v.getWidth() > 0 ? (ProfileLocationCell) v : null;
        }
        if (v instanceof ViewGroup) {
            final ViewGroup g = (ViewGroup) v;
            for (int i = 0; i < g.getChildCount(); i++) {
                final ProfileLocationCell c = findCell(g.getChildAt(i));
                if (c != null) {
                    return c;
                }
            }
        }
        return null;
    }

    /** One line per start / end in the script's log: the real uptime (clip time = (uptime - t0) / timeScale of the "positioned" line) and the geometry in dp. */
    private static void log(Run r, String phase) {
        final float d = AndroidUtilities.density;
        PromoDemoScript.log(PromoDemoScript.obj("event", "zoomTransition", "phase", (r.open ? "open " : "close ") + phase,
                "uptime", SystemClock.uptimeMillis(), "durationMs", r.c.durationMs,
                "thumbLeftDp", Math.round(r.from.left / d * 10) / 10.0, "thumbTopDp", Math.round(r.from.top / d * 10) / 10.0,
                "pinXDp", r.pinKnown ? Math.round(r.pin[0] / d * 10) / 10.0 : null, "pinYDp", r.pinKnown ? Math.round(r.pin[1] / d * 10) / 10.0 : null));
    }

    private static float mix(float a, float b, float t) {
        return a + (b - a) * t;
    }

    private static float clamp01(float v) {
        return v < 0f ? 0f : Math.min(v, 1f);
    }
}

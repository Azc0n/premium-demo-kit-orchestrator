package org.telegram.messenger.promodemo;

import android.animation.ValueAnimator;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.ui.Components.CubicBezierInterpolator;

/**
 * business_links, stage 2 (pipeline/review-2026-11-09/DECISIONS.md items 38 and 8): the in-app browser closes when
 * the app would minimise it into the bottom tab strip.
 *
 * <p>In the product a link tapped on a page that opens a chat ({@code LaunchActivity.dismissAllWeb()} from
 * {@code ActionBarLayout.presentFragment}) turns the browser sheet into a tab of {@code BottomSheetTabs}: a 60 dp
 * strip at the screen's bottom that every screen is then laid out above. In a take whose chat is laid out inside the
 * top window (script "usefulHeight") that strip stood under the composer as an empty pale panel for the whole chat
 * segment. With the profile key below the sheet is dismissed the way its own close button does it
 * ({@code ArticleViewer.Sheet.dismiss(false)}: it slides down over the screen under it and is destroyed), so no tab
 * and no strip ever exist.
 *
 * <p>Profile: {@code "businessLinksDemo": {"website": {"close": {"duration": 500, "curve": [0.4, 0, 0.2, 1]}}}}.
 * {@code close} present = close instead of minimising; {@code duration} (clip ms: a ValueAnimator duration, the
 * device's animator scale stretches it) and {@code curve} (a cubic bezier) replace the product's 250 ms
 * EASE_OUT_QUINT for that close, both optional ({@code "close": {}} = the product's own timing). Without the key
 * nothing changes.
 */
public final class PromoDemoWebClose {

    private PromoDemoWebClose() {
    }

    private static JSONObject config() {
        if (!PromoDemo.isEnabled()) {
            return null;
        }
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final JSONObject demo = profile != null && profile.raw != null ? profile.raw.optJSONObject("businessLinksDemo") : null;
        final JSONObject site = demo != null ? demo.optJSONObject("website") : null;
        return site != null ? site.optJSONObject("close") : null;
    }

    /** True when a browser sheet that would be minimised into the tab strip must be closed instead. */
    public static boolean closesInsteadOfTabs() {
        return config() != null;
    }

    /** The close animation's duration and curve from the profile, when it names them (the sheet's dismiss animator). */
    public static void applyCloseTiming(ValueAnimator animator) {
        final JSONObject close = config();
        if (close == null || animator == null) {
            return;
        }
        final long duration = close.optLong("duration", 0);
        if (duration > 0) {
            animator.setDuration(duration);
        }
        final JSONArray curve = close.optJSONArray("curve");
        if (curve != null && curve.length() == 4) {
            // the interpolator's constructor throws for an x outside [0, 1]: a typo in a profile must not end a take
            final double x1 = Math.max(0.0, Math.min(1.0, curve.optDouble(0, 0.0)));
            final double x2 = Math.max(0.0, Math.min(1.0, curve.optDouble(2, 1.0)));
            animator.setInterpolator(new CubicBezierInterpolator(x1, curve.optDouble(1, 0.0), x2, curve.optDouble(3, 1.0)));
        }
    }
}

package org.telegram.messenger.promodemo;

import android.os.SystemClock;
import android.util.Log;

import java.util.concurrent.ConcurrentHashMap;

/**
 * Clock shared by hand-drawn effects during a slowed emulator capture.
 * All users keep their ordinary clock outside the demo. Animator and Lottie
 * already have their own time scaling, so never pass either through here.
 */
public final class VisualClock {
    private VisualClock() {}

    private static final ConcurrentHashMap<String, Sample> samples = new ConcurrentHashMap<>();
    private static final class Sample {
        long last = Long.MIN_VALUE / 2;
        long previous;
    }

    public static int option(String setting, int fallback) {
        if (!PromoDemo.isEnabled()) return fallback;
        final PromoDemoProfile profile = PromoDemo.getProfile();
        if (profile == null || profile.raw == null) return fallback;
        final org.json.JSONObject options = profile.raw.optJSONObject("visualClock");
        return options == null ? fallback : options.optInt(setting, fallback);
    }

    public static long now(String layer, long original) {
        if (!PromoDemo.isEnabled()) return original;
        // Duration-only visual sources share an elapsed clock. Wall time in
        // the demo is periodically fixed for the status bar.
        final long elapsed = SystemClock.elapsedRealtime();
        final long stamp = PromoDemo.elapsed(elapsed);
        final PromoDemoProfile profile = PromoDemo.getProfile();
        if (profile != null && profile.raw != null && profile.raw.optBoolean("traceVisualClock", false)) {
            Sample s = samples.get(layer);
            if (s == null) {
                samples.putIfAbsent(layer, new Sample());
                s = samples.get(layer);
            }
            if (elapsed - s.last >= 900) {
                final long real = s.previous == 0 ? 0 : elapsed - s.last;
                final long drawn = s.previous == 0 ? 0 : stamp - s.previous;
                s.last = elapsed;
                s.previous = stamp;
                Log.i("DemoClock", layer + " real=" + real + " virtual=" + drawn + " scale=" + PromoDemo.timeScale());
            }
        }
        return stamp;
    }

    /** Legacy per-refresh increments, for components without a previous timestamp. */
    public static float step(float nominalMs) {
        return nominalMs / PromoDemo.timeScale();
    }
}

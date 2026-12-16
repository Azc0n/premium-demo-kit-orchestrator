package org.telegram.messenger.promodemo;

import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.SystemClock;
import android.util.Log;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import androidx.recyclerview.widget.RecyclerView;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.DialogObject;
import org.telegram.messenger.MediaDataController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.MessagesStorage;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.RequestDelegate;
import org.telegram.tgnet.RequestDelegateTimestamp;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.messenger.utils.Choreographer60FpsContent;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.INavigationLayout;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.ChatGreetingsView;
import org.telegram.ui.Components.RLottieDrawable;
import org.telegram.ui.DialogsActivity;
import org.telegram.ui.LaunchActivity;
import org.telegram.ui.MainTabsActivity;
import org.telegram.ui.ProfileActivity;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileWriter;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * The platform-neutral clip script (pipeline/docs/script-schema.md): {@code script.json} from the profile folder
 * ({@code "script": "script.json"} in the profile, or {@code -e cmd script -e path <abs>}), executed inside the app
 * on the app's own views. Stages (broadcast {@code -e cmd script -e stage <stage>}):
 * <ul>
 *   <li>{@code prepare}: the start state ({@code start.screen}) programmatically, then, with {@code warmup}, every
 *   beat once unrecorded and a reset to the exact start; logs {@code ready}.</li>
 *   <li>{@code go}: a 100 ms black flash (the recording's time anchor; it lies inside the lead and is cut away),
 *   {@code positioned} with the device uptime, the lead, the beats, {@code done} at duration + tail; writes
 *   {@code taps.json}.</li>
 * </ul>
 * Every line of the log is JSON (logcat tag PromoDemo, "script " prefix, and {@code files/promo-demo/out/autopilot.log}):
 * a beat as {@code {"beat","action","target","scheduled","actual","x","y"}} in clip seconds and dp, an error as
 * {@code {"beat","error"}} (the take fails).
 *
 * <p>Press timing (convention (a) of the Android skill): the device's long-press and tap timeouts are real time, so a
 * {@code tap} holds the finger {@value #TAP_MS} ms real whatever the time scale, a {@code longPress} fires its
 * long-press recognizer 0.4 s real = 0.4 / timeScale s of the clip after the finger lands, and {@code hold} is clip
 * seconds (the finger stays down hold × timeScale real). Drags cross the touch slop in their first sample.
 */
public final class PromoDemoScript {

    private static final String TAG = PromoDemo.TAG;
    /** Real ms a tap keeps the finger down (V5: 33ms crisp 2-frame tap matching iOS V5). */
    static final int TAP_MS = 33;
    private static final long SAMPLE_MS = 8;
    private static final long FLASH_MS = 100;

    /** One beat of the script. */
    public static final class Beat {
        int index;
        double t;
        String action = "wait";
        String target;
        boolean hidden;
        boolean inWarmup = true; // "warmup": false — skipped by the warm-up pass (translations: no translation toggled there)
        boolean onlyWarmup;      // "warmupOnly": true — run by the warm-up pass only (saved_tags: the menu closed instead of tagging)
        double hold = 0.5;
        String from, to;
        double duration = 0.4;
        String easing = "emphasized";
        boolean slop = true;
        double holdEnd;
        double by;
        String text;
        boolean rollIn = true;
        double stagger = 0.042;
        String screen, peer;
        JSONObject params;
        String name;
        double until = -1;
        String note;
    }

    static final class Start {
        String screen = "chatList";
        String peer;
        String folder;
        String scroll;
        /** With scroll "infoBlockUnderNavBar": the card's top this many dp below the bar (business_hours stage 2). */
        float scrollOffset;
        JSONObject params;
    }

    public File file;
    public String feature, region = "top", theme, language = "en";
    public double duration, lead = 0.5, tail = 0.5;
    public boolean warmup;
    Start start = new Start();
    final ArrayList<Beat> beats = new ArrayList<>();
    /** Clip seconds after a send until it is confirmed by itself; < 0 = only the confirmSentMessages command confirms. */
    double autoConfirm = -1;
    /** more_upload (stage 2, DECISIONS 48): every confirmed send is also read by the chat (✓✓, a group's outbox too). */
    boolean confirmRead;
    int tapMs = TAP_MS;
    /** The soft keyboard may appear (script "keyboard": true); by default a take never shows it or a caret. */
    boolean keyboard;
    /** List rows show their press ripple (script "pressHighlight", default true); false = the ring overlay is the only touch feedback. */
    boolean pressHighlight = true;
    int slideTransitionMs = 400;
    /**
     * Android: the Location screen rests with its sheet's top edge this many dp from the screen's top (script
     * "locationSheetTop"); < 0 = the app's own resting position (13.2 opens a shared place with the sheet at the bottom,
     * outside a top 603 dp window). A state the user reaches by pulling the sheet up; demo-only.
     */
    int locationSheetTop = -1;
    /**
     * Android: a chat lays out as if a keyboard filled the screen below this many pt of the 402-pt screen (script
     * "usefulHeight", e.g. 603 = the composer on the top window's bottom edge); 0 = the app's own layout.
     */
    int usefulHeight;
    /**
     * away_message (stage 2): the chat list (and what the glass samples of it) ends at this window line, dp (script
     * "listClipBottom" = the composer island's top): a message sliding in rises from that edge and nothing shows in the
     * gaps around the island. 0 = the crop line's own clip.
     */
    float listClipBottom, listClipTop;
    int greetingStickerDp = 112, lockIconDp = 78;

    public static int greetingStickerDp() {
        final PromoDemoScript script = current;
        return PromoDemo.isEnabled() && script != null ? script.greetingStickerDp : 112;
    }

    public static int lockIconDp() {
        final PromoDemoScript script = current;
        return PromoDemo.isEnabled() && script != null ? script.lockIconDp : 78;
    }
    /**
     * away_message (stage 2): a message inserted into the chat (and the rows it pushes) moves for this many clip ms on
     * this cubic bezier — script {@code "insertAnimation": {"duration": 433, "curve": [0.35, 0, 0.05, 0.9]}}, the old
     * clip's reply insert (26 frames, a soft start and a long ease-out). 0 / null = the app's 250 ms.
     */
    long insertDurationMs;
    android.view.animation.Interpolator insertInterpolator;
    /** The chat wallpaper keeps its gradient position when a message is sent (script "stillBackground"; the loop's last frame = its first). */
    boolean stillBackground;
    /** faster_download: no scroll-down button in the chat (script "hidePagedown"). */
    boolean hidePagedown;
    /** saved_tags: the message context menu stays above this dp line (script "menuBottomDp": the crop's bottom), 0 = the app's own. */
    int menuBottomDp;
    /** todo: the attach sheet is laid out inside the usefulHeight box (script "sheetInCrop"), so it opens inside the clip. */
    boolean sheetInCrop;
    /** todo: the attach sheet opens with its top this many dp below the screen's top (script "sheetTopDp"); 0 = the app's 2/5. */
    int sheetTopDp;
    /** todo: the deletion dust (ThanosEffect) runs this much faster than the app's (script "dustSpeed"; the old clip's 0.9 s). */
    float dustSpeed = 1f;
    /** todo (stage 2): the dust's left-to-right release takes this share of the app's sweep (script "dustSweep"; grain life unchanged). */
    float dustSweep = 1f;

    private static volatile PromoDemoScript current;
    private static HandlerThread thread;
    private static Handler handler;
    private static long t0;

    /** ai_compose (stage 2): the take's clip origin (uptime ms), so a demo overlay steps its frames mid-slot. */
    static long clipT0() {
        return t0;
    }
    private static boolean recording;
    private static final ArrayList<JSONObject> taps = new ArrayList<>();
    private static FileWriter logWriter;
    private static int errors;

    private PromoDemoScript() {}

    // ---------------------------------------------------------------- loading

    public static boolean isActive() {
        return PromoDemo.isEnabled() && current != null;
    }

    public static PromoDemoScript current() {
        return current;
    }

    /** No soft keyboard and no caret while a script is loaded (unless it sets "keyboard": true). */
    public static boolean noKeyboard() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && !s.keyboard;
    }

    /**
     * No press ripple on list rows (RecyclerListView's selector) while a script with "pressHighlight": false is loaded:
     * at 5x slow motion the ripple's fade-out steps its alpha every other frame (holds in the sped-up take), and the
     * old clips show no press feedback besides the composited ring.
     */
    public static int menuBottomPx() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.menuBottomDp > 0 ? AndroidUtilities.dp(s.menuBottomDp) : 0;
    }

    /**
     * Stage 2: screens pushed / popped while a script is loaded slide over the full width for this many clip ms
     * (script "slideTransitionMs", default 400; 0 = the product's own 150 ms fade + 48 dp shift).
     */
    public static int slideTransitionMs() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null ? s.slideTransitionMs : 0;
    }

    // Reference tracks in 402-pt screen coordinates. Use cubic interpolation
    // to preserve both the short acceleration and the spring's long landing.
    private float[] slideOpen, slideClose;
    private static float[] readSlide(JSONArray points) {
        if (points == null || points.length() < 3) return null;
        float[] track = new float[points.length()];
        for (int i=0; i<track.length; i++) track[i] = (float)points.optDouble(i, 0) / 402f;
        return track;
    }
    public static boolean trackedSlide() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && (s.slideOpen != null || s.slideClose != null);
    }
    public static float slideCurve(boolean open, float p, float fallback) {
        final PromoDemoScript s = current;
        if (s == null || !PromoDemo.isEnabled()) return fallback;
        float[] track = open ? s.slideOpen : s.slideClose;
        if (track == null || p <= 0 || p >= 1) return track == null ? fallback : p;
        float x = p * (track.length - 1);
        int i = Math.min(track.length - 2, (int)x);
        float t = x - i, a = track[i], b = track[i + 1];
        float m = i > 0 ? .5f * (b - track[i-1]) : 0f;
        float n = i+2 < track.length ? .5f * (track[i+2] - a) : 0f;
        return a + (b-a)*(t*t*(3f-2f*t)) + t*(1f-t)*(m*(1f-t) - n*t);
    }

    public static boolean noPressHighlight() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && !s.pressHighlight;
    }

    /** The Location screen's resting sheet top in dp from the screen's top (script "locationSheetTop"), -1 = the app's own. */
    public static int locationSheetTopDp() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null ? s.locationSheetTop : -1;
    }

    /** The chat's crop line from the script's "usefulHeight" (pt of the 402-pt screen), in px; 0 = none. */
    public static int usefulHeightPx() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.usefulHeight > 0 ? Math.round(s.usefulHeight * AndroidUtilities.density) : 0;
    }

    /**
     * The script's "insertAnimation" applies only to the list's animations that start within this window (uptime ms),
     * opened by an {@code injectMessage} command: the injected reply and the rows it pushes. The sent message's own
     * insertion keeps the app's timing — with the slower curve it outlived the send flight (250 ms) and the bubble
     * dropped 16 px when the flight ended, then crept back up (away_message, independent review 2026-11-14).
     */
    static volatile long insertArmedUntil;

    private static boolean insertArmed() {
        return android.os.SystemClock.uptimeMillis() < insertArmedUntil;
    }

    /** Script "insertAnimation".duration in clip ms while armed by an injected message; 0 = the app's own. */
    public static long insertDurationMs() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && insertArmed() ? s.insertDurationMs : 0;
    }

    /** Script "insertAnimation".curve while armed by an injected message; null = the app's own. */
    public static android.view.animation.Interpolator insertInterpolator() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && insertArmed() ? s.insertInterpolator : null;
    }

    /** Optional upper boundary of the live message list in the capture window. */
    public static int listClipTopPx() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.listClipTop > 0 ? AndroidUtilities.dp(s.listClipTop) : 0;
    }

    /** Script "listClipBottom" (dp of the window) in px; 0 = none. */
    public static int listClipBottomPx() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.listClipBottom > 0 ? Math.round(s.listClipBottom * AndroidUtilities.density) : 0;
    }

    /** The deletion dust's speed factor (script "dustSpeed"), 1 = the app's. */
    public static float dustSpeed() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.dustSpeed > 0 ? s.dustSpeed : 1f;
    }

    /** The deletion dust's sweep share (script "dustSweep"), 1 = the app's. */
    public static float dustSweep() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.dustSweep > 0 ? s.dustSweep : 1f;
    }

    /** The attach sheet's height cap in px (script "sheetInCrop" + "usefulHeight"); 0 = the app's own. */
    public static int sheetBoxPx() {
        final PromoDemoScript s = current;
        return s != null && s.sheetInCrop ? usefulHeightPx() : 0;
    }

    /**
     * The attach sheet's open height term (the gallery's and the poll/checklist page's "availableHeight / 5 * 2"): from
     * the script's "sheetTopDp" (the sheet's top then rests there; a page puts its top {@code pageOffsetDp} below the
     * term: the gallery 29, the checklist 9, measured), else {@code fallback}.
     */
    public static int sheetOpenTermPx(int fallback, int pageOffsetDp) {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.sheetTopDp > 0 ? AndroidUtilities.dp(s.sheetTopDp - pageOffsetDp) : fallback;
    }

    /** faster_download: the chat's scroll-down button stays hidden (script "hidePagedown": the clip starts scrolled up). */
    public static boolean hidePagedown() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.hidePagedown;
    }

    /** The wallpaper stays where it is when a message is sent (script "stillBackground"). */
    public static boolean stillBackground() {
        final PromoDemoScript s = current;
        return PromoDemo.isEnabled() && s != null && s.stillBackground;
    }

    /** The screen height in px (the window metrics include the system bars; displaySize does not). */
    static int screenHeightPx() {
        try {
            if (android.os.Build.VERSION.SDK_INT >= 30 && LaunchActivity.instance != null) {
                return LaunchActivity.instance.getWindowManager().getCurrentWindowMetrics().getBounds().height();
            }
        } catch (Throwable ignore) {
        }
        return AndroidUtilities.displaySize.y;
    }

    /** Called from {@link PromoDemo#installIfRequested}: the profile's "script" file, if any. */
    static void prepare(PromoDemoProfile profile) {
        final String name = profile != null && profile.raw != null ? profile.raw.optString("script", null) : null;
        if (name == null || name.isEmpty()) {
            return;
        }
        final File f = profile.resolve(name);
        try {
            current = load(f);
            Log.i(TAG, "script loaded: " + f + " (" + current.beats.size() + " beats, " + current.duration + " s)");
        } catch (Throwable e) {
            Log.e(TAG, "script: cannot load " + f, e);
        }
    }

    public static PromoDemoScript load(File f) throws Exception {
        final byte[] data;
        try (InputStream in = new FileInputStream(f)) {
            data = new byte[(int) f.length()];
            int off = 0;
            while (off < data.length) {
                final int r = in.read(data, off, data.length - off);
                if (r < 0) break;
                off += r;
            }
        }
        final JSONObject json = new JSONObject(new String(data, StandardCharsets.UTF_8));
        final PromoDemoScript s = new PromoDemoScript();
        s.file = f;
        s.feature = json.optString("feature", f.getParentFile() != null ? f.getParentFile().getName() : "clip");
        s.region = json.optString("region", "top");
        s.theme = json.optString("theme", null);
        s.language = json.optString("language", "en");
        s.duration = json.optDouble("duration", 0);
        s.lead = json.optDouble("lead", 0.5);
        s.tail = json.optDouble("tail", 0.5);
        s.warmup = json.optBoolean("warmup", false);
        s.autoConfirm = json.optDouble("autoConfirm", -1);
        s.confirmRead = json.optBoolean("confirmRead", false);
        s.tapMs = json.optInt("tapMs", TAP_MS);
        s.keyboard = json.optBoolean("keyboard", false);
        s.pressHighlight = json.optBoolean("pressHighlight", true);
        s.slideTransitionMs = json.optInt("slideTransitionMs", 400);
        s.slideOpen = readSlide(json.optJSONArray("slideOpen402"));
        s.slideClose = readSlide(json.optJSONArray("slideClose402"));
        s.locationSheetTop = json.optInt("locationSheetTop", -1);
        PromoDemoLocationZoom.configure(json.optJSONObject("zoomTransition")); // business_location stage 2 (DECISIONS 26): {duration, curve[4], dim, fromScale, windowBottom, thumbFade}; absent = no zoom
        s.usefulHeight = json.optInt("usefulHeight", 0);
        s.greetingStickerDp = Math.max(96, Math.min(180, json.optInt("greetingStickerDp", 112)));
        s.lockIconDp = Math.max(64, Math.min(128, json.optInt("lockIconDp", 78)));
        s.listClipTop = (float) json.optDouble("listClipTop", 0);
        s.listClipBottom = (float) json.optDouble("listClipBottom", 0);
        final JSONObject insert = json.optJSONObject("insertAnimation");
        if (insert != null) {
            s.insertDurationMs = Math.round(insert.optDouble("duration", 0));
            final JSONArray curve = insert.optJSONArray("curve");
            if (curve != null && curve.length() == 4) {
                s.insertInterpolator = new org.telegram.ui.Components.CubicBezierInterpolator(curve.optDouble(0), curve.optDouble(1), curve.optDouble(2), curve.optDouble(3));
            }
        }
        s.hidePagedown = json.optBoolean("hidePagedown", false);
        s.menuBottomDp = json.optInt("menuBottomDp", 0);
        s.stillBackground = json.optBoolean("stillBackground", false);
        s.sheetInCrop = json.optBoolean("sheetInCrop", false);
        s.sheetTopDp = json.optInt("sheetTopDp", 0);
        s.dustSpeed = (float) json.optDouble("dustSpeed", 1.0);
        s.dustSweep = (float) json.optDouble("dustSweep", 1.0);
        final JSONObject st = json.optJSONObject("start");
        if (st != null) {
            s.start.screen = st.optString("screen", "chatList");
            s.start.peer = st.has("peer") ? st.optString("peer") : null;
            s.start.folder = st.has("folder") ? st.optString("folder") : null;
            s.start.scroll = st.has("scroll") ? st.optString("scroll") : null;
            s.start.scrollOffset = (float) st.optDouble("scrollOffset", 0);
            s.start.params = st.optJSONObject("params");
        }
        final JSONArray arr = json.optJSONArray("beats");
        for (int i = 0; arr != null && i < arr.length(); i++) {
            final JSONObject o = arr.getJSONObject(i);
            final Beat b = new Beat();
            b.index = i;
            b.t = o.optDouble("t", 0);
            b.action = o.optString("action", "wait");
            b.target = o.has("target") ? o.optString("target") : null;
            if (b.target == null && o.has("x") && o.has("y")) {
                b.target = o.optDouble("x") + "," + o.optDouble("y");
            }
            b.hidden = o.optBoolean("hidden", false);
            b.inWarmup = o.optBoolean("warmup", true);
            b.onlyWarmup = o.optBoolean("warmupOnly", false);
            b.hold = o.optDouble("hold", 0.5);
            b.from = pointArg(o.opt("from"));
            b.to = pointArg(o.opt("to"));
            b.duration = o.optDouble("duration", "scroll".equals(b.action) ? 0 : 0.4);
            b.easing = o.optString("easing", "emphasized");
            b.slop = o.optBoolean("slop", true);
            b.holdEnd = o.optDouble("holdEnd", 0);
            b.by = o.optDouble("by", 0);
            b.text = o.has("text") ? o.optString("text") : null;
            b.rollIn = o.optBoolean("rollIn", true);
            b.stagger = o.optDouble("stagger", 0.042);
            b.screen = o.has("screen") ? o.optString("screen") : null;
            b.peer = o.has("peer") ? o.optString("peer") : null;
            b.params = o.optJSONObject("params");
            b.name = o.has("name") ? o.optString("name") : null;
            b.until = o.optDouble("until", -1);
            b.note = o.has("note") ? o.optString("note") : null;
            s.beats.add(b);
        }
        Collections.sort(s.beats, (a, b) -> a.t != b.t ? Double.compare(a.t, b.t) : Integer.compare(a.index, b.index));
        if (s.duration <= 0) {
            double last = 0;
            for (Beat b : s.beats) last = Math.max(last, b.t);
            s.duration = last;
        }
        return s;
    }

    /** A target name, or [x, y] in dp as "x,y". */
    private static String pointArg(Object v) {
        if (v == null) {
            return null;
        }
        if (v instanceof JSONArray && ((JSONArray) v).length() == 2) {
            return ((JSONArray) v).optDouble(0) + "," + ((JSONArray) v).optDouble(1);
        }
        return v.toString();
    }

    // ---------------------------------------------------------------- stages

    /** Broadcast entry: loads {@code path} when given, then runs the stage on the script thread. */
    public static synchronized void start(String stage, String path) {
        if (path != null && !path.isEmpty()) {
            try {
                current = load(new File(path));
                Log.i(TAG, "script loaded: " + path + " (" + current.beats.size() + " beats)");
            } catch (Throwable e) {
                Log.e(TAG, "script: cannot load " + path, e);
                return;
            }
        }
        if (current == null) {
            Log.e(TAG, "script: none loaded (profile \"script\" or -e path)");
            return;
        }
        if (thread == null) {
            thread = new HandlerThread("promo-demo-script");
            thread.start();
            handler = new Handler(thread.getLooper());
        }
        final String st = stage == null || stage.isEmpty() ? "all" : stage;
        handler.post(() -> run(st));
    }

    private static void run(String stage) {
        final PromoDemoScript s = current;
        try {
            switch (stage) {
                case "prepare":
                    s.prepareStage();
                    break;
                case "go":
                    s.goStage();
                    break;
                case "warmup":
                    s.playBeats(false);
                    break;
                case "reset":
                    s.resetToStart();
                    s.positionStart();
                    break;
                case "all":
                    s.prepareStage();
                    s.goStage();
                    break;
                default:
                    log(obj("event", "error", "error", "unknown stage '" + stage + "'"));
            }
        } catch (Throwable e) {
            errors++;
            Log.e(TAG, "script stage " + stage + " failed", e);
            log(obj("event", "error", "stage", stage, "error", String.valueOf(e)));
        }
    }

    private void prepareStage() throws Exception {
        openLog(true);
        errors = 0;
        final float ts = PromoDemo.timeScale();
        log(obj("event", "prepare", "feature", feature, "start", start.screen + (start.peer != null ? "(" + start.peer + ")" : ""),
                "warmup", warmup, "timeScale", ts, "duration", duration, "lead", lead, "tail", tail, "beats", beats.size(),
                "density", AndroidUtilities.density, "screenDp", (AndroidUtilities.displaySize.x / AndroidUtilities.density) + "x" + (screenHeightPx() / AndroidUtilities.density)));
        positionStart();
        // The last-seen demo opens a private chat from a profile. Bootstrap the offline reaction
        // catalog on the UI thread even if no chat list requested it during app launch.
        if ("last_seen".equals(feature) && "profile".equals(start.screen)) {
            AndroidUtilities.runOnUIThread(() -> org.telegram.messenger.MediaDataController.getInstance(
                org.telegram.messenger.UserConfig.selectedAccount).loadReactions(false, 0));
        }
        settle(1.0);
        if (warmup) {
            log(obj("event", "warmup start"));
            playBeats(false);
            settle(0.5);
            log(obj("event", "warmup done"));
            resetToStart();
            positionStart();
            settle(1.5);
        }
        stopGreetingDriver();
        log(obj("event", "ready", "errors", errors));
    }

    private void goStage() {
        openLog(false);
        synchronized (taps) {
            taps.clear();
        }
        final float ts = PromoDemo.timeScale();
        final long positioned = flash();
        t0 = positioned + (long) (lead * 1000 * ts);
        log(obj("event", "positioned", "uptime", positioned, "t0", t0, "lead", lead, "timeScale", ts));
        playBeats(true);
        sleepUntil(t0 + (long) ((duration + tail) * 1000 * ts));
        final long now = SystemClock.uptimeMillis();
        log(obj("event", "done", "uptime", now, "clip", (now - t0) / 1000.0 / ts, "errors", errors));
        stopGreetingDriver();
        writeTaps();
    }

    // ---------------------------------------------------------------- the beats

    private void playBeats(boolean record) {
        recording = record;
        final float ts = PromoDemo.timeScale();
        if (!record) {
            t0 = SystemClock.uptimeMillis() + 300;
        }
        for (Beat b : beats) {
            final long due = t0 + (long) (b.t * 1000 * ts);
            if (!record && !b.inWarmup) {
                continue;
            }
            if (record && b.onlyWarmup) {
                continue;
            }
            try {
                runBeat(b, due, ts, record);
            } catch (PromoDemoTargets.NotFound e) {
                errors++;
                Log.e(TAG, "script beat " + b.index + " " + b.action + " " + b.target + ": " + e.getMessage());
                log(beatLog(b, record, "error", e.getMessage()));
            } catch (Throwable e) {
                errors++;
                Log.e(TAG, "script beat " + b.index + " " + b.action + " failed", e);
                log(beatLog(b, record, "error", String.valueOf(e)));
            }
            if ("end".equals(b.action)) {
                break;
            }
        }
        recording = false;
    }

    private void runBeat(Beat b, long due, float ts, boolean record) throws Exception {
        switch (b.action) {
            case "tap":
            case "longPress": {
                final PromoDemoAutopilot.Point p = resolveBefore(b.target, due);
                sleepUntil(due);
                final long down = SystemClock.uptimeMillis();
                if ("tap".equals(b.action) && b.params != null && !b.params.optBoolean("touch", true)) {
                    // last_seen: the ring only (params.touch false): the control's own action is a command (the
                    // product's action there would open another screen)
                    final double actual = clip(down, ts);
                    log(beatLog(b, record, "actual", actual, "x", screenDpX(p), "y", screenDpY(p), "touch", false));
                    if (record && !b.hidden) {
                        addTap(obj("t", actual, "x", screenDpX(p), "y", screenDpY(p), "kind", "tap"));
                    }
                    break;
                }
                if ("tap".equals(b.action) && b.params != null && b.params.optBoolean("click", false)) {
                    // message_privacy: the list row's click without a touch (no ripple); the ring comes from taps.json
                    final boolean clicked = ui(() -> isOtherWindow(p.root) ? clickViewAt(p.root, p.x, p.y) : clickListRowAt(p.x, p.y));
                    final double actual = clip(down, ts);
                    log(beatLog(b, record, "actual", actual, "x", screenDpX(p), "y", screenDpY(p), "click", clicked));
                    if (!clicked) {
                        throw new PromoDemoTargets.NotFound(b.target + ": no list row to click there");
                    }
                    if (record && !b.hidden) {
                        addTap(obj("t", actual, "x", screenDpX(p), "y", screenDpY(p), "kind", "tap"));
                    }
                    break;
                }
                PromoDemoAutopilot.inject(MotionEvent.ACTION_DOWN, down, down, p.x, p.y, p.root);
                if ("tap".equals(b.action)) {
                    SystemClock.sleep(Math.max(1, tapMs));
                } else {
                    sleepUntil(down + (long) (b.hold * 1000 * ts));
                }
                PromoDemoAutopilot.inject(MotionEvent.ACTION_UP, down, SystemClock.uptimeMillis(), p.x, p.y, p.root);
                final double actual = clip(down, ts);
                log(beatLog(b, record, "actual", actual, "x", screenDpX(p), "y", screenDpY(p)));
                if (record && !b.hidden) {
                    final JSONObject tap = obj("t", actual, "x", screenDpX(p), "y", screenDpY(p), "kind", "tap".equals(b.action) ? "tap" : "press");
                    if (!"tap".equals(b.action)) {
                        tap.put("hold", b.hold);
                    }
                    addTap(tap);
                }
                break;
            }
            case "drag": {
                final String fromName = b.from != null ? b.from : b.target;
                final JSONArray byDp = b.params != null ? b.params.optJSONArray("by") : null;
                if (fromName == null || (b.to == null && byDp == null)) {
                    throw new PromoDemoTargets.NotFound("drag needs from (or target) and to (or params.by [dx, dy] dp)");
                }
                final PromoDemoAutopilot.Point from = resolveBefore(fromName, due);
                // quick_replies: params.by = an offset in dp from the start point (the panel's expand drag)
                final PromoDemoAutopilot.Point to = b.to != null ? resolve(b.to)
                        : new PromoDemoAutopilot.Point(from.x + AndroidUtilities.dp((float) byDp.optDouble(0)), from.y + AndroidUtilities.dp((float) byDp.optDouble(1)), from.root);
                if (b.to != null && b.to.startsWith("settings.sliderValue:") && "settings.slider".equals(fromName)) {
                    // message_privacy: the price slider driven through its own drag callback, eased from its thumb to the
                    // value's position (a touch drag lands off by the touch slop and the slider's snapping); the ring
                    // shows the drag from the thumb to the target
                    final int value = Integer.parseInt(b.to.substring(b.to.lastIndexOf(':') + 1).trim());
                    final org.telegram.ui.Cells.SlideIntChooseView[] slider = {null};
                    final float[] p01 = new float[2];
                    ui(() -> {
                        slider[0] = PromoDemoTargets.slider();
                        if (slider[0] != null) {
                            p01[0] = slider[0].promoDemoProgress();
                            p01[1] = slider[0].promoDemoProgressFor(value);
                        }
                        return null;
                    });
                    if (slider[0] == null) {
                        throw new PromoDemoTargets.NotFound(b.to + ": no slider on screen");
                    }
                    sleepUntil(due);
                    final long start = SystemClock.uptimeMillis();
                    final int durationMs = Math.max(1, (int) (b.duration * 1000 * ts));
                    long t;
                    while ((t = SystemClock.uptimeMillis()) - start < durationMs) {
                        final float p = p01[0] + (p01[1] - p01[0]) * PromoDemoAutopilot.ease(b.easing, (t - start) / (float) durationMs);
                        ui(() -> {
                            slider[0].promoDemoDragTo(p, false);
                            return null;
                        });
                        SystemClock.sleep(SAMPLE_MS);
                    }
                    ui(() -> {
                        slider[0].promoDemoDragTo(p01[1], true);
                        return null;
                    });
                    final double actual = clip(start, ts);
                    log(beatLog(b, record, "actual", actual, "x", screenDpX(from), "y", screenDpY(from), "toX", screenDpX(to), "toY", screenDpY(to), "value", value, "driven", true));
                    if (record && !b.hidden) {
                        final JSONObject tap = obj("t", actual, "x", screenDpX(from), "y", screenDpY(from), "kind", "drag", "duration", b.duration);
                        tap.put("to", new JSONArray().put(screenDpX(to)).put(screenDpY(to)));
                        addTap(tap);
                    }
                    break;
                }
                sleepUntil(due);
                final long down = drag(from, to.x, to.y, (int) (b.duration * 1000 * ts), b.easing, b.slop, (int) (b.holdEnd * 1000 * ts));
                final double actual = clip(down, ts);
                log(beatLog(b, record, "actual", actual, "x", screenDpX(from), "y", screenDpY(from), "toX", screenDpX(to), "toY", screenDpY(to)));
                if (record && !b.hidden) {
                    final JSONObject tap = obj("t", actual, "x", screenDpX(from), "y", screenDpY(from), "kind", "drag", "duration", b.duration);
                    tap.put("to", new JSONArray().put(screenDpX(to)).put(screenDpY(to)));
                    addTap(tap);
                }
                break;
            }
            case "scroll": {
                sleepUntil(due);
                final long at = SystemClock.uptimeMillis();
                final int dy = AndroidUtilities.dp((float) b.by);
                final int durationMs = b.duration > 0 ? (int) (b.duration * 1000) : Integer.MIN_VALUE; // RecyclerView.UNDEFINED_DURATION (package-private); the ViewFlinger scales a duration by the time scale
                final String name = b.target;
                if ("searchTags".equals(name)) {
                    // saved_tags: the chat's tag strip scrolled (no finger) until params.toItem's chip stands at the left
                    // edge; params.duration (clip s, else the beat's), params.easing "easeOut" (default) or "easeInOut"
                    String item = b.params != null ? b.params.optString("toItem", null) : null;
                    if (item != null && item.startsWith("searchTags.item:")) {
                        item = item.substring("searchTags.item:".length());
                    }
                    final String label = item;
                    final int ms = b.params != null && b.params.has("duration") ? (int) (b.params.optDouble("duration") * 1000) : (int) (b.duration * 1000);
                    final android.view.animation.Interpolator interp = b.params != null && "easeInOut".equals(b.params.optString("easing"))
                            ? org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH : org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT;
                    final int[] dx = {0};
                    ui(() -> {
                        dx[0] = PromoDemoSavedTags.scrollStrip(label, ms, interp);
                        return null;
                    });
                    if (dx[0] == Integer.MIN_VALUE) {
                        throw new PromoDemoTargets.NotFound("scroll searchTags: no strip or no chip '" + label + "'");
                    }
                    log(beatLog(b, record, "actual", clip(at, ts), "dx", dx[0], "toItem", label));
                    break;
                }
                if ("attachBar".equals(name)) {
                    // todo: the attach sheet's button row scrolled left until params.until (a button label) is fully in
                    // view at its end; params.easing "decelerate" (default) or "easeInOut"
                    final String until = b.params != null ? b.params.optString("until", null) : null;
                    final String easing = b.params != null ? b.params.optString("easing", "decelerate") : "decelerate";
                    final int[] dx = {0};
                    ui(() -> {
                        dx[0] = PromoDemoTodo.scrollAttachBar(until, durationMs, easing);
                        return null;
                    });
                    log(beatLog(b, record, "actual", clip(at, ts), "dx", dx[0], "until", until));
                    break;
                }
                if (b.params != null && b.params.has("toMessage")) {
                    // faster_download: the message params.toMessage (n-th from the bottom) to params.topOffset dp of the
                    // screen over the beat's duration; params.easing "easeOut" (default) | "easeInOut" | "linear"
                    final int n = b.params.optInt("toMessage");
                    final float y = (float) b.params.optDouble("topOffset", 0);
                    final String ease = b.params.optString("easing", "easeOut");
                    final float[] dyPx = ui(() -> {
                        final float[] d = scrollMessageTo(n, y, false);
                        final android.view.animation.Interpolator in = "linear".equals(ease) ? new android.view.animation.LinearInterpolator()
                                : "easeInOut".equals(ease) ? org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH : org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT;
                        PromoDemoTargets.list(name).smoothScrollBy(0, Math.round(d[0]), durationMs, in);
                        return d;
                    });
                    log(beatLog(b, record, "actual", clip(at, ts), "toMessage", n, "topOffset", y, "dyDp", dyPx[0] / AndroidUtilities.density));
                    break;
                }
                // translations: the beat's "easing" (easeInOut | easeOut | linear); otherwise the RecyclerView's own
                final android.view.animation.Interpolator byEase = "fling".equals(b.easing) ? (android.view.animation.Interpolator) t -> {
                            // no_ads: a run-up from a third of the top speed, then a long decay (as the iOS demo's "fling")
                            final double u = t < 0.15 ? 0.35 * t + (0.65 / 0.3) * t * t : t - 0.04875;
                            return (float) (1.0 - Math.pow(1.0 - u / 0.95125, 3.5));
                        } : "easeInOut".equals(b.easing) ? org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH
                        : "easeOut".equals(b.easing) ? org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT
                        : "linear".equals(b.easing) ? new android.view.animation.LinearInterpolator() : null;
                final boolean toEnd = b.params != null && b.params.optBoolean("toEnd", false);
                ui(() -> {
                    final RecyclerView list = PromoDemoTargets.list(name);
                    int by = dy;
                    if (toEnd) {
                        // rich_formatting: to the list's end (what is left of its scroll range), params.margin dp short of it.
                        // stage 2 (DECISIONS 55): the exact distance once the list's last row is laid out
                        // (PromoDemoRichStage2.remainingToEnd); the scroll range is LinearLayoutManager's estimate from the
                        // visible rows' average height: it overshot and the take's scroll hit the end at full speed ~2 s early
                        final int exact = PromoDemoRichStage2.remainingToEnd(list);
                        by = Math.max(0, (exact >= 0 ? exact : list.computeVerticalScrollRange() - list.computeVerticalScrollOffset() - list.computeVerticalScrollExtent())
                                - AndroidUtilities.dp((float) b.params.optDouble("margin", 0)));
                        log(obj("event", "scroll toEnd", "exact", exact >= 0, "byDp", Math.round(by / AndroidUtilities.density)));
                    }
                    list.smoothScrollBy(0, by, durationMs, byEase);
                    return null;
                });
                log(beatLog(b, record, "actual", clip(at, ts), "by", b.by));
                break;
            }
            case "type": {
                if (b.text == null) {
                    throw new PromoDemoTargets.NotFound("type needs text");
                }
                if (b.params != null && b.params.has("maxLines") && (b.target == null || "composer.input".equals(b.target))) {
                    // rich_formatting (stage 2, DECISIONS 55): the composer's field grows to params.maxLines lines, set
                    // before the beat's time on the still empty field; the product's 6 kept only the draft's last 6 lines
                    // in view and its title above the field's top edge
                    PromoDemoRichStage2.composerMaxLines(b.params.optInt("maxLines", 6));
                }
                // stage 2 (DECISIONS item 3): the composer's placeholder fades for 100 ms of clip time instead of
                // vanishing in one frame. The fade starts params.hintFadeLag frames (default 2) after the beat: a
                // rolled-in glyph takes several frames to become visible, so the placeholder is gone as the first
                // glyph shows (a fade that ended at the beat left the field empty for 6-7 frames).
                // params.hintFade false = the old instant drop
                sleepUntil(due);
                // (the composer is the target "composer.input" or no target at all: the first version tested for null only,
                // and away_message's beat, which names the target, kept the instant drop)
                if ((b.target == null || "composer.input".equals(b.target)) && (b.params == null || b.params.optBoolean("hintFade", true))) {
                    final long lagMs = (long) ((b.params != null ? b.params.optDouble("hintFadeLag", 2) : 2) / 60.0 * 1000 * ts);
                    final boolean faded = ui(() -> {
                        final ChatActivity c = PromoDemoTargets.chat();
                        final android.widget.EditText f = c != null && c.getChatActivityEnterView() != null ? c.getChatActivityEnterView().getEditField() : null;
                        return f instanceof org.telegram.ui.Components.EditTextBoldCursor && ((org.telegram.ui.Components.EditTextBoldCursor) f).promoDemoFadeHint(lagMs);
                    });
                    if (faded) {
                        log(obj("event", "placeholder fade", "armedAt", clip(SystemClock.uptimeMillis(), ts), "lagMs", lagMs));
                    }
                }
                final long at = SystemClock.uptimeMillis();
                PromoDemoRollIn.type(b.target, b.text, b.rollIn, b.stagger, b.params != null ? b.params.optDouble("glyph", PromoDemoRollIn.DURATION_S) : PromoDemoRollIn.DURATION_S, ts,
                        b.params != null && b.params.optBoolean("append", false), b.params != null && b.params.optBoolean("filterOnce", false));
                log(beatLog(b, record, "actual", clip(at, ts), "text", b.text));
                break;
            }
            case "open": {
                sleepUntil(due);
                final long at = SystemClock.uptimeMillis();
                open(b.screen, b.peer, b.params, false);
                log(beatLog(b, record, "actual", clip(at, ts), "screen", b.screen, "peer", b.peer));
                break;
            }
            case "back": {
                PromoDemoAutopilot.Point p = null;
                try {
                    p = resolveBefore("nav.back", due);
                } catch (PromoDemoTargets.NotFound ignore) {
                }
                sleepUntil(due);
                final long down = SystemClock.uptimeMillis();
                if (p != null) {
                    PromoDemoAutopilot.inject(MotionEvent.ACTION_DOWN, down, down, p.x, p.y, p.root);
                    SystemClock.sleep(Math.max(1, tapMs));
                    PromoDemoAutopilot.inject(MotionEvent.ACTION_UP, down, SystemClock.uptimeMillis(), p.x, p.y, p.root);
                    log(beatLog(b, record, "actual", clip(down, ts), "x", screenDpX(p), "y", screenDpY(p)));
                } else {
                    ui(() -> {
                        if (LaunchActivity.instance != null) {
                            LaunchActivity.instance.onBackPressed();
                        }
                        return null;
                    });
                    log(beatLog(b, record, "actual", clip(down, ts), "via", "onBackPressed"));
                }
                break;
            }
            case "wait": {
                sleepUntil(due);
                log(beatLog(b, record, "actual", clip(SystemClock.uptimeMillis(), ts)));
                break;
            }
            case "probe": { // debugging: the target's live position, no touch
                sleepUntil(due);
                final PromoDemoAutopilot.Point p = resolve(b.target);
                log(beatLog(b, record, "actual", clip(SystemClock.uptimeMillis(), ts), "x", screenDpX(p), "y", screenDpY(p),
                        "window", p.root != null ? p.root.getClass().getSimpleName() : "none"));
                break;
            }
            case "effect": {
                sleepUntil(due);
                final long at = SystemClock.uptimeMillis();
                final long untilUptime = b.until >= 0 ? t0 + (long) (b.until * 1000 * ts) : -1;
                PromoDemoEffects.start(b.name, b.params, untilUptime);
                log(beatLog(b, record, "actual", clip(at, ts), "name", b.name));
                break;
            }
            case "command": {
                if ("switchChat".equals(b.name)) {
                    sleepUntil(due);
                    final long at = SystemClock.uptimeMillis();
                    switchChat(b.params, at, ts);
                    log(beatLog(b, record, "actual", clip(at, ts), "name", b.name, "ready", clip(SystemClock.uptimeMillis(), ts)));
                    break;
                }
                if ("playSticker".equals(b.name)) {
                    // todo: a chat message's sticker driven like the greeting card's (below), found by params.message
                    sleepUntil(due - 400);
                    final long at = playGreetingSticker(b.params, due);
                    log(beatLog(b, record, "actual", clip(at, ts), "name", b.name));
                    break;
                }
                if ("playGreetingSticker".equals(b.name)) {
                    // armed ahead of its time and fired on the first 60 fps content tick at or after it (see the method)
                    sleepUntil(due - 400);
                    final long at = playGreetingSticker(b.params, due);
                    log(beatLog(b, record, "actual", clip(at, ts), "name", b.name));
                    break;
                }
                sleepUntil(due);
                final long at = SystemClock.uptimeMillis();
                command(b.name, b.params);
                log(beatLog(b, record, "actual", clip(at, ts), "name", b.name));
                break;
            }
            case "end": {
                sleepUntil(due);
                log(beatLog(b, record, "actual", clip(SystemClock.uptimeMillis(), ts)));
                break;
            }
            default:
                throw new PromoDemoTargets.NotFound("unknown action '" + b.action + "'");
        }
    }

    /** Resolves the target shortly before its time so the touch lands on schedule; the position is the live one. */
    private static PromoDemoAutopilot.Point resolveBefore(String target, long due) {
        sleepUntil(due - 120);
        return resolve(target);
    }

    static PromoDemoAutopilot.Point resolve(String target) {
        final Object[] out = new Object[1];
        ui(() -> {
            try {
                out[0] = PromoDemoTargets.resolveOnUi(target);
            } catch (PromoDemoTargets.NotFound e) {
                out[0] = e;
            }
            return null;
        });
        if (out[0] instanceof PromoDemoTargets.NotFound) {
            throw (PromoDemoTargets.NotFound) out[0];
        }
        if (out[0] == null) {
            throw new PromoDemoTargets.NotFound(target + ": not resolved (UI thread busy?)");
        }
        return (PromoDemoAutopilot.Point) out[0];
    }

    /** A finger drag: down, an immediate slop step, the eased path, an optional rest, up. Returns the down time. */
    private static long drag(PromoDemoAutopilot.Point from, float x2, float y2, int durationMs, String easing, boolean slop, int holdMs) {
        final float x1 = from.x, y1 = from.y;
        final View root = from.root;
        final long down = SystemClock.uptimeMillis();
        PromoDemoAutopilot.inject(MotionEvent.ACTION_DOWN, down, down, x1, y1, root);
        float startP = 0f;
        final float len = (float) Math.hypot(x2 - x1, y2 - y1);
        if (slop && len > 0) {
            startP = Math.min(0.08f, AndroidUtilities.dp(10) / len); // past the touch slop at once, as a real finger is
            PromoDemoAutopilot.inject(MotionEvent.ACTION_MOVE, down, down + 1, x1 + (x2 - x1) * startP, y1 + (y2 - y1) * startP, root);
        }
        long t;
        while ((t = SystemClock.uptimeMillis()) - down < durationMs) {
            final float p = startP + (1f - startP) * PromoDemoAutopilot.ease(easing, (t - down) / (float) Math.max(1, durationMs));
            PromoDemoAutopilot.inject(MotionEvent.ACTION_MOVE, down, t, x1 + (x2 - x1) * p, y1 + (y2 - y1) * p, root);
            SystemClock.sleep(SAMPLE_MS);
        }
        final long end = SystemClock.uptimeMillis();
        PromoDemoAutopilot.inject(MotionEvent.ACTION_MOVE, down, end, x2, y2, root);
        while ((t = SystemClock.uptimeMillis()) - end < holdMs) {
            PromoDemoAutopilot.inject(MotionEvent.ACTION_MOVE, down, t, x2, y2, root);
            SystemClock.sleep(SAMPLE_MS);
        }
        PromoDemoAutopilot.inject(MotionEvent.ACTION_UP, down, SystemClock.uptimeMillis(), x2, y2, root);
        return down;
    }

    // ---------------------------------------------------------------- start state, warm-up reset

    /** The start screen, programmatically and without animation; waits until it is laid out. */
    private void positionStart() throws Exception {
        final String screen = start.screen == null ? "chatList" : start.screen;
        log(obj("event", "position", "screen", screen, "peer", start.peer));
        open(screen, start.peer, start.params, true);
        if ("chatList".equals(screen)) {
            if (start.folder != null) {
                final PromoDemoAutopilot.Point p = resolve("chatList.folder:" + start.folder);
                final long down = SystemClock.uptimeMillis();
                PromoDemoAutopilot.inject(MotionEvent.ACTION_DOWN, down, down, p.x, p.y, p.root);
                SystemClock.sleep(tapMs);
                PromoDemoAutopilot.inject(MotionEvent.ACTION_UP, down, SystemClock.uptimeMillis(), p.x, p.y, p.root);
                settle(0.6);
            }
            ui(() -> {
                final DialogsActivity d = PromoDemoTargets.dialogs();
                if (d != null) {
                    d.promoDemoResetToLaunchState(0);
                }
                return null;
            });
        }
        if (start.scroll != null) {
            applyStartScroll(screen, start.scroll, start.scrollOffset);
        }
    }

    /**
     * faster_download: the chat's n-th message from the bottom (PromoDemoTargets.message) moved so that its bubble's top
     * is at {@code yDp} of the screen: at once ({@code instant}, scrolling the list until the cell is laid out), or
     * returns the distance left [px] for an animated scroll. On the UI thread.
     */
    static float[] scrollMessageTo(int n, float yDp, boolean instant) {
        final ChatActivity chat = PromoDemoTargets.chat();
        if (chat == null || chat.getChatListView() == null) {
            throw new PromoDemoTargets.NotFound("scroll toMessage: no chat on screen");
        }
        final RecyclerView list = chat.getChatListView();
        final org.telegram.messenger.MessageObject m = PromoDemoTargets.message(chat, n, null, "message[" + n + "]");
        for (int attempt = 0; attempt < 24; attempt++) {
            final org.telegram.ui.Cells.ChatMessageCell cell = anyCellOf(chat, m);
            if (cell != null) {
                final int[] loc = new int[2];
                cell.getLocationInWindow(loc);
                final float top = loc[1] + cell.getBackgroundDrawableTop();
                final float dy = top - AndroidUtilities.dpf2(yDp);
                if (instant && Math.abs(dy) >= 1) {
                    list.scrollBy(0, Math.round(dy));
                    continue;
                }
                return new float[]{dy};
            }
            if (!instant) {
                // more_upload: the target is off the laid-out range (the chat jumped to the bottom on a send) — move a
                // laid-out message by the offset both had in the start position instead
                final Float startTarget = START_TOPS.get(m.getId());
                for (int i = 0; startTarget != null && i < list.getChildCount(); i++) {
                    final View child = list.getChildAt(i);
                    if (!(child instanceof org.telegram.ui.Cells.ChatMessageCell) || ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject() == null) {
                        continue;
                    }
                    final org.telegram.ui.Cells.ChatMessageCell anchor = (org.telegram.ui.Cells.ChatMessageCell) child;
                    final Float startAnchor = START_TOPS.get(anchor.getMessageObject().getId());
                    if (startAnchor == null) {
                        continue;
                    }
                    final int[] loc = new int[2];
                    anchor.getLocationInWindow(loc);
                    final float top = loc[1] + anchor.getBackgroundDrawableTop();
                    return new float[]{top - (AndroidUtilities.dpf2(yDp) + startAnchor - startTarget)};
                }
                throw new PromoDemoTargets.NotFound("scroll toMessage: message[" + n + "] is not laid out");
            }
            // not laid out: towards older messages (an older message is above)
            list.scrollBy(0, -list.getHeight() / 2);
        }
        return null;
    }

    /** The n-th message's bubble top in dp of the screen (null when not laid out). */
    static Float messageTopDp(int n) {
        final ChatActivity chat = PromoDemoTargets.chat();
        if (chat == null) {
            return null;
        }
        final org.telegram.ui.Cells.ChatMessageCell cell = anyCellOf(chat, PromoDemoTargets.message(chat, n, null, "message[" + n + "]"));
        if (cell == null) {
            return null;
        }
        final int[] loc = new int[2];
        cell.getLocationInWindow(loc);
        return (loc[1] + cell.getBackgroundDrawableTop()) / AndroidUtilities.density;
    }

    /**
     * more_upload: the messages this session sent in the open chat deleted at once (no item animation), and — with
     * params.toMessage / topOffset — that message put back at that y (dp) before the next frame is drawn, so a deletion
     * below the fold does not move the visible list.
     */
    private static void deleteSent(JSONObject params) {
        final ChatActivity chat = ui(PromoDemoTargets::chat);
        if (chat == null) {
            throw new PromoDemoTargets.NotFound("deleteSent: no chat is open");
        }
        final long did = chat.getDialogId();
        final ArrayList<Integer> ids;
        synchronized (sentIds) {
            final ArrayList<Integer> l = sentIds.remove(did);
            ids = l == null ? new ArrayList<>() : new ArrayList<>(l);
        }
        final int n = params != null ? params.optInt("toMessage", -1) : -1;
        final float y = params != null ? (float) params.optDouble("topOffset", 0) : 0;
        ui(() -> {
            final RecyclerView list = chat.getChatListView();
            final RecyclerView.ItemAnimator animator = list.getItemAnimator();
            list.setItemAnimator(null);
            if (!ids.isEmpty()) {
                MessagesController.getInstance(UserConfig.selectedAccount).deleteMessages(ids, null, null, did, 0, false, 0, true);
            }
            if (n >= 0) {
                list.getViewTreeObserver().addOnPreDrawListener(new android.view.ViewTreeObserver.OnPreDrawListener() {
                    int passes;
                    @Override
                    public boolean onPreDraw() {
                        try {
                            final float[] d = scrollMessageTo(n, y, false);
                            if (d != null && Math.abs(d[0]) >= 1) {
                                list.scrollBy(0, Math.round(d[0]));
                            }
                        } catch (Throwable ignore) {
                            // not laid out on this pass
                        }
                        if (++passes >= 3) {
                            list.getViewTreeObserver().removeOnPreDrawListener(this);
                            list.setItemAnimator(animator);
                        }
                        return true;
                    }
                });
            } else {
                list.post(() -> list.setItemAnimator(animator));
            }
            return null;
        });
        log(obj("event", "deleteSent", "dialog", did, "ids", String.valueOf(ids)));
    }

    /** A message's cell in the list, visible or not (alpha, partly off screen). */
    /** Bubble tops [px of the window] by message id in the start position ("message:" start scroll). */
    private static final java.util.HashMap<Integer, Float> START_TOPS = new java.util.HashMap<>();

    private static void recordStartTops() {
        START_TOPS.clear();
        final ChatActivity chat = PromoDemoTargets.chat();
        final RecyclerView list = chat != null ? chat.getChatListView() : null;
        for (int i = 0; list != null && i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof org.telegram.ui.Cells.ChatMessageCell && ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject() != null) {
                final org.telegram.ui.Cells.ChatMessageCell cell = (org.telegram.ui.Cells.ChatMessageCell) child;
                final int[] loc = new int[2];
                cell.getLocationInWindow(loc);
                START_TOPS.put(cell.getMessageObject().getId(), (float) (loc[1] + cell.getBackgroundDrawableTop()));
            }
        }
    }

    static org.telegram.ui.Cells.ChatMessageCell anyCellOf(ChatActivity chat, org.telegram.messenger.MessageObject m) {
        final RecyclerView list = chat.getChatListView();
        for (int i = 0; list != null && m != null && i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof org.telegram.ui.Cells.ChatMessageCell && ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject() != null
                    && ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject().getId() == m.getId()) {
                return (org.telegram.ui.Cells.ChatMessageCell) child;
            }
        }
        return null;
    }

    private void applyStartScroll(String screen, String scroll, float scrollOffset) throws Exception {
        if ("top".equals(scroll)) {
            return;
        }
        if ("infoBlockUnderNavBar".equals(scroll)) {
            // a profile's info block (its first row, the bio) pinned right under the collapsed header bar
            if (!"profile".equals(screen)) {
                throw new PromoDemoTargets.NotFound("start.scroll 'infoBlockUnderNavBar' needs start.screen \"profile\"");
            }
            final Integer row = ui(() -> {
                final ProfileActivity p = PromoDemoTargets.profile();
                return p == null ? -2 : p.promoDemoPinInfo(scrollOffset);
            });
            if (row == null || row < 0) {
                throw new PromoDemoTargets.NotFound("start.scroll 'infoBlockUnderNavBar': " + (row != null && row == -2 ? "no profile on screen" : "the profile has no bio row (seed the contact's bio)"));
            }
            settle(0.5);
            log(obj("event", "startScroll", "scroll", scroll, "row", row));
            return;
        }
        if (scroll.startsWith("message:")) {
            // faster_download: "message:<n>:<y>" — the n-th message from the bottom with its bubble's top at y dp of the
            // screen (the loop's scroll brings another message to the same y)
            final String[] parts = scroll.split(":");
            if (parts.length != 3 || !"chat".equals(screen)) {
                throw new PromoDemoTargets.NotFound("start.scroll '" + scroll + "': message:<n>:<y dp> on a chat");
            }
            final int n = Integer.parseInt(parts[1].trim());
            final float y = Float.parseFloat(parts[2].trim());
            // no_ads: an older message may not be loaded yet (the chat opens with its newest few) — scroll until it is
            final int[] loadPass = {0};
            for (int load = 0; load < 10; load++) {
                final boolean loaded = ui(() -> {
                    final ChatActivity c = PromoDemoTargets.chat();
                    try {
                        PromoDemoTargets.message(c, n, null, "message[" + n + "]");
                        return true;
                    } catch (PromoDemoTargets.NotFound e) {
                        if (c != null && c.getChatListView() != null) {
                            final StringBuilder ids = new StringBuilder();
                            for (org.telegram.messenger.MessageObject m : c.messages) {
                                ids.append(m.getId()).append(m.isDateObject ? "d" : "").append(' ');
                            }
                            log(obj("event", "startScrollLoad", "pass", loadPass[0], "messages", ids.toString()));
                            c.getChatListView().scrollBy(0, (loadPass[0] % 2 == 0 ? -1 : 1) * AndroidUtilities.dp(1500));
                        }
                        loadPass[0]++;
                        return false;
                    }
                });
                if (loaded) {
                    break;
                }
                settle(0.6);
                if (load == 2 && start != null && start.peer != null) {
                    // the chat opened before the seeder's history pages were stored: open it again (a fresh first load)
                    log(obj("event", "startScrollReopen", "peer", start.peer));
                    open("chat", start.peer, null, true);
                    settle(1.0);
                }
            }
            for (int pass = 0; pass < 3; pass++) {
                final float[] off = ui(() -> scrollMessageTo(n, y, true));
                settle(0.3);
                if (off != null && Math.abs(off[0]) < 1) {
                    break;
                }
            }
            log(obj("event", "startScroll", "scroll", scroll, "geometry", ui(() -> messageTopDp(n))));
            ui(() -> {
                recordStartTops();
                return null;
            });
            return;
        }
        final float dpValue;
        try {
            dpValue = Float.parseFloat(scroll);
        } catch (NumberFormatException e) {
            throw new PromoDemoTargets.NotFound("start.scroll '" + scroll + "' is not implemented on Android (a number of dp, \"top\" or, on a profile, \"infoBlockUnderNavBar\")");
        }
        final String list = "chat".equals(screen) ? "chat" : "profile".equals(screen) ? "profile" : "settings".equals(screen) ? "settings" : "chatList";
        ui(() -> {
            PromoDemoTargets.list(list).scrollBy(0, AndroidUtilities.dp(dpValue));
            return null;
        });
        settle(0.3);
    }

    /**
     * Navigation without a visible tap: chatList (back to the root, optional folder), chat(peer), profile(peer),
     * settings (the Settings tab; params.page = a fragment class under org.telegram.ui to push on top).
     */
    private void open(String screen, String peer, JSONObject params, boolean fromRoot) throws Exception {
        final String sc = screen == null ? "chatList" : screen;
        // params.animated (a chat pushed with the app's transition): the beat returns as soon as the chat is there, the
        // next beats keep their times (the crop line is applied at the push)
        final boolean quick = "chat".equals(sc) && params != null && params.optBoolean("animated", false);
        switch (sc) {
            case "chatList": {
                ui(() -> {
                    popToRoot();
                    selectTab("chats");
                    return null;
                });
                waitFor("chat list", () -> {
                    final DialogsActivity d = PromoDemoTargets.dialogs();
                    return d != null && d.promoDemoListView() != null && d.promoDemoListView().getChildCount() > 0;
                });
                break;
            }
            case "chat": {
                final long did = dialogId(peer);
                final TLRPC.Document greeting = emptyChatGreeting(peer);
                ui(() -> {
                    if (fromRoot) {
                        popToRoot();
                    }
                    final Bundle args = new Bundle();
                    if (did > 0) {
                        args.putLong("user_id", did);
                    } else {
                        args.putLong("chat_id", -did);
                    }
                    final BaseFragment last = LaunchActivity.getLastFragment();
                    final ChatActivity chat = new ChatActivity(args);
                    if (greeting != null) {
                        // a seeded chat without messages: the greeting card with the profile's sticker and no history load
                        // (what DialogsActivity does for a chat that has no dialog yet)
                        chat.setPreloadedSticker(greeting, true);
                    } else if (emptySeededChat(peer)) {
                        // business_intro: an empty chat with no greeting sticker (its card comes from the business intro)
                        // must not load history either, or the swallowed request leaves a spinner on screen
                        chat.forceEmptyHistory();
                    }
                    // params.animated (business_bots): the app's own push transition instead of an instant cut
                    final boolean instant = params == null || !params.optBoolean("animated", false);
                    if (last != null) {
                        last.presentFragment(chat, false, instant);
                    } else {
                        LaunchActivity.instance.presentFragment(chat, false, instant);
                    }
                    if (!instant && chat.getFragmentView() != null) {
                        // laid out at the crop line during the push (the views exist once it is presented)
                        PromoDemoRollIn.quietComposer(chat);
                        final int useful = usefulHeightPx();
                        final View root = LaunchActivity.instance.getWindow().getDecorView();
                        if (useful > 0 && root.getHeight() > useful) {
                            chat.promoDemoKeyboardSpaceNow(root.getHeight() - useful);
                        }
                    }
                    return null;
                });
                waitFor("chat " + peer, () -> {
                    final ChatActivity c = PromoDemoTargets.chat();
                    return c != null && c.getChatListView() != null && c.getChatActivityEnterView() != null
                            && (c.getChatListView().getChildCount() > 0 || c.promoDemoEmptyShown());
                });
                ui(() -> {
                    PromoDemoRollIn.quietComposer(PromoDemoTargets.chat());
                    return null;
                });
                if (!quick) {
                    applyUsefulHeight();
                }
                break;
            }
            case "profile": {
                // gifts: peer "me" = the own profile (my_profile: the gift sheet's upgrade button is the owner's)
                final boolean me = "me".equals(peer);
                final long did = me ? org.telegram.messenger.UserConfig.getInstance(org.telegram.messenger.UserConfig.selectedAccount).getClientUserId() : dialogId(peer);
                ui(() -> {
                    if (fromRoot) {
                        popToRoot();
                    }
                    final Bundle args = new Bundle();
                    if (me) {
                        args.putBoolean("my_profile", true);
                    }
                    if (did > 0) {
                        args.putLong("user_id", did);
                    } else {
                        args.putLong("chat_id", -did);
                    }
                    final BaseFragment last = LaunchActivity.getLastFragment();
                    final ProfileActivity profile = new ProfileActivity(args);
                    if (last != null) {
                        last.presentFragment(profile, false, true);
                    } else {
                        LaunchActivity.instance.presentFragment(profile, false, true);
                    }
                    return null;
                });
                waitFor("profile " + peer, () -> {
                    final ProfileActivity p = PromoDemoTargets.profile();
                    return p != null && p.getListView() != null && p.getListView().getChildCount() > 0;
                });
                if (PromoDemoLastSeen.pillForPremium() && !me) {
                    Thread.sleep(520);
                    ui(() -> {
                        ProfileActivity p = PromoDemoTargets.profile();
                        if (p != null) p.promoDemoRevealPortrait();
                        return null;
                    });
                }
                break;
            }
            case "profileTab": {
                // emoji_status: the main tabs' Profile tab (the own profile: the status picker from the star after the name)
                ui(() -> {
                    popToRoot();
                    selectTab("profile");
                    return null;
                });
                waitFor("profile tab", () -> {
                    final ProfileActivity p = PromoDemoTargets.profile();
                    return p != null && p.getFragmentView() != null && p.getFragmentView().isLaidOut();
                });
                break;
            }
            case "settings": {
                final String page = params != null ? params.optString("page", null) : null;
                ui(() -> {
                    popToRoot(); // a main tab: everything above the tabs goes
                    selectTab("settings");
                    return null;
                });
                waitFor("settings tab", () -> {
                    final BaseFragment f = PromoDemoTargets.fragment();
                    return f != null && !(f instanceof DialogsActivity) && !(f instanceof ChatActivity)
                            && (f instanceof ProfileActivity || f.getClass().getSimpleName().contains("Settings"))
                            && f.getFragmentView() != null && f.getFragmentView().isLaidOut();
                });
                if (page != null && !page.isEmpty()) {
                    ui(() -> {
                        final BaseFragment f = fragmentByName(page, params);
                        final BaseFragment last = LaunchActivity.getLastFragment();
                        if (last != null) {
                            last.presentFragment(f, false, true);
                        }
                        return null;
                    });
                    waitFor("settings page " + page, () -> {
                        final BaseFragment f = PromoDemoTargets.fragment();
                        return f != null && f.getFragmentView() != null && f.getFragmentView().isLaidOut();
                    });
                }
                break;
            }
            default:
                throw new PromoDemoTargets.NotFound("open: unknown screen '" + sc + "' (chatList, chat, profile, settings)");
        }
        if (!quick) {
            settle(0.3);
        }
    }

    private static BaseFragment fragmentByName(String page) throws Exception {
        return fragmentByName(page, null);
    }

    private static BaseFragment fragmentByName(String page, JSONObject params) throws Exception {
        final String cls = page.contains(".") ? page : "org.telegram.ui." + page;
        final Class<?> c = Class.forName(cls);
        if (params != null && params.has("rulesType")) {
            // message_privacy: PrivacyControlActivity(int rulesType) (Privacy > Messages = 10)
            return (BaseFragment) c.getConstructor(int.class).newInstance(params.optInt("rulesType"));
        }
        try {
            return (BaseFragment) c.getConstructor().newInstance();
        } catch (NoSuchMethodException e) {
            return (BaseFragment) c.getConstructor(Bundle.class).newInstance(new Bundle());
        }
    }

    /** The greeting sticker for a seeded peer that has no messages (the empty chat's card); null otherwise. */
    private static boolean emptySeededChat(String peer) {
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final PromoDemoProfile.Peer p = profile != null && peer != null ? profile.findPeer(peer) : null;
        return p != null && p.messages.isEmpty();
    }

    /**
     * business_intro: the next chat behind a cross-fade — a snapshot of the window covers it, the chat is pushed on top
     * without animation (empty, its intro card; the chat applies the script's usefulHeight from its first frame), the
     * snapshot fades out linearly over `fade` clip s from `settle` s after the beat (device-animator scaled), and the
     * previous chat leaves the stack once the fade is done. Nothing waits in between, so no frame of the clip freezes.
     */
    private void switchChat(JSONObject params, long at, float ts) throws Exception {
        final String peer = params != null ? params.optString("peer", null) : null;
        if (peer == null) {
            throw new PromoDemoTargets.NotFound("switchChat needs a peer");
        }
        final float settle = params != null ? (float) params.optDouble("settle", 0) : 0f;
        final float fade = params != null ? (float) params.optDouble("fade", 0.6) : 0.6f;
        final long did = dialogId(peer);
        final boolean empty = emptySeededChat(peer);
        if ("lines".equals(params.optString("style", "fade"))) {
            // business_intro (stage 2, DECISIONS 37): the old card's lines go before the new card's come in
            PromoDemoChatDissolve.run(() -> {
                final BaseFragment previous = LaunchActivity.getLastFragment();
                final Bundle args = new Bundle();
                if (did > 0) {
                    args.putLong("user_id", did);
                } else {
                    args.putLong("chat_id", -did);
                }
                final ChatActivity chat = new ChatActivity(args);
                if (empty) {
                    chat.forceEmptyHistory();
                }
                if (previous != null) {
                    previous.presentFragment(chat, false, true);
                } else {
                    LaunchActivity.instance.presentFragment(chat, false, true);
                }
                PromoDemoRollIn.quietComposer(chat);
                final int useful = usefulHeightPx();
                final View root = LaunchActivity.instance.getWindow().getDecorView();
                if (useful > 0 && root.getHeight() > useful) {
                    chat.promoDemoKeyboardSpaceNow(root.getHeight() - useful);
                }
                return chat;
            }, settle, fade);
            log(obj("event", "switched chat", "peer", peer, "style", "lines", "ms", SystemClock.uptimeMillis() - at));
            return;
        }
        final View cover = coverWindow();
        ui(() -> {
            final BaseFragment previous = LaunchActivity.getLastFragment();
            final Bundle args = new Bundle();
            if (did > 0) {
                args.putLong("user_id", did);
            } else {
                args.putLong("chat_id", -did);
            }
            final ChatActivity chat = new ChatActivity(args);
            if (empty) {
                chat.forceEmptyHistory();
            }
            if (previous != null) {
                previous.presentFragment(chat, false, true);
            } else {
                LaunchActivity.instance.presentFragment(chat, false, true);
            }
            PromoDemoRollIn.quietComposer(chat);
            final int useful = usefulHeightPx();
            final View root = LaunchActivity.instance.getWindow().getDecorView();
            if (useful > 0 && root.getHeight() > useful) {
                chat.promoDemoKeyboardSpaceNow(root.getHeight() - useful);
            }
            if (cover != null) {
                // one fade step already on the first frame: a full-opacity snapshot would repeat the frame before it
                final float step = 1f / Math.max(1f, fade * 60f);
                cover.setAlpha(1f - step);
                cover.animate().alpha(0f).setStartDelay((long) (settle * 1000)).setDuration((long) (fade * 1000 * (1f - step)))
                        .setInterpolator(new android.view.animation.LinearInterpolator())
                        .withEndAction(() -> {
                            if (cover.getParent() instanceof android.view.ViewGroup) {
                                ((android.view.ViewGroup) cover.getParent()).removeView(cover);
                            }
                            if (previous instanceof ChatActivity) {
                                previous.removeSelfFromStack();
                            }
                        }).start();
            } else if (previous instanceof ChatActivity) {
                previous.removeSelfFromStack();
            }
            return null;
        });
        log(obj("event", "switched chat", "peer", peer, "coverMs", SystemClock.uptimeMillis() - at, "cover", cover != null));
    }


    private static void parkWhenLoaded(int frame, long until) {
        final org.telegram.ui.Components.BackupImageView view = businessLinksHeaderView();
        final org.telegram.ui.Components.RLottieDrawable lottie = view != null && view.isAttachedToWindow() ? view.getImageReceiver().getLottieAnimation() : null;
        if (lottie != null) {
            view.getImageReceiver().setAllowStartLottieAnimation(false);
            lottie.stop();
            lottie.setCurrentFrame(frame, false, false); // not a reset frame: that sets the animation running
            lottie.stop();
            view.invalidate();
            log(obj("event", "header parked on its return", "frame", frame));
            return;
        }
        if (android.os.SystemClock.uptimeMillis() < until) {
            AndroidUtilities.runOnUIThread(() -> parkWhenLoaded(frame, until), 4);
        } else {
            log(obj("event", "header park: the list never came back"));
        }
    }

    /**
     * The header animation's image view (a TopViewCell: business_links' Links to Chat, business_bots' Chat Automation) of
     * the topmost screen on the stack that has one, or null.
     */
    private static org.telegram.ui.Components.BackupImageView businessLinksHeaderView() {
        if (LaunchActivity.instance == null) {
            return null;
        }
        final List<BaseFragment> stack = LaunchActivity.instance.getActionBarLayout().getFragmentStack();
        for (int s = stack.size() - 1; s >= 0; s--) {
            final View root = stack.get(s).getFragmentView();
            if (root == null) {
                continue;
            }
            final List<View> found = new ArrayList<>();
            PromoDemoTargets.collect(root, found, v -> v instanceof org.telegram.ui.Components.TopViewCell);
            if (!found.isEmpty()) {
                return ((org.telegram.ui.Components.TopViewCell) found.get(0)).imageView;
            }
        }
        return null;
    }

    /** A PixelCopy snapshot of the window laid over it (an ImageView on the decor view); nil when the copy fails. */
    static View coverWindow() {
        final java.util.concurrent.CountDownLatch shot = new java.util.concurrent.CountDownLatch(1);
        final android.graphics.Bitmap[] bitmap = new android.graphics.Bitmap[1];
        final int[] result = {-1};
        ui(() -> {
            final android.app.Activity a = LaunchActivity.instance;
            final View decor = a.getWindow().getDecorView();
            bitmap[0] = android.graphics.Bitmap.createBitmap(decor.getWidth(), decor.getHeight(), android.graphics.Bitmap.Config.ARGB_8888);
            android.view.PixelCopy.request(a.getWindow(), bitmap[0], r -> {
                result[0] = r;
                shot.countDown();
            }, new android.os.Handler(android.os.Looper.getMainLooper()));
            return null;
        });
        try {
            shot.await(3, java.util.concurrent.TimeUnit.SECONDS);
        } catch (InterruptedException ignore) {
        }
        if (result[0] != android.view.PixelCopy.SUCCESS) {
            return null;
        }
        return ui(() -> {
            final android.app.Activity a = LaunchActivity.instance;
            final android.view.ViewGroup decor = (android.view.ViewGroup) a.getWindow().getDecorView();
            final android.widget.ImageView cover = new android.widget.ImageView(a);
            cover.setImageBitmap(bitmap[0]);
            cover.setScaleType(android.widget.ImageView.ScaleType.FIT_XY);
            decor.addView(cover, new android.widget.FrameLayout.LayoutParams(android.widget.FrameLayout.LayoutParams.MATCH_PARENT, android.widget.FrameLayout.LayoutParams.MATCH_PARENT));
            return cover;
        });
    }

    private static TLRPC.Document emptyChatGreeting(String peer) {
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final PromoDemoProfile.Peer p = profile != null && peer != null ? profile.findPeer(peer) : null;
        return p != null && p.messages.isEmpty() ? PromoDemoAway.greetingSticker() : null;
    }

    /**
     * The open chat laid out as if an in-app keyboard filled the screen below the script's usefulHeight: the composer
     * sits on the crop line (the quote clip's layout, PromoDemoQuote.bottomReserve), the field never takes focus.
     */
    private static void applyUsefulHeight() {
        final int useful = usefulHeightPx();
        if (useful <= 0) {
            return;
        }
        ui(() -> {
            final ChatActivity chat = PromoDemoTargets.chat();
            final View root = chat != null && chat.getFragmentView() != null ? chat.getFragmentView().getRootView() : null;
            if (root != null && root.getHeight() > useful) {
                chat.promoDemoKeyboardSpace(root.getHeight() - useful);
                log(obj("event", "usefulHeight", "px", useful, "reserve", root.getHeight() - useful));
            }
            return null;
        });
        settle(0.3);
    }

    static long dialogId(String peer) {
        if (peer == null) {
            throw new PromoDemoTargets.NotFound("a chat/profile start needs a peer name");
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final long did = seeder != null ? seeder.dialogId(peer) : 0;
        if (did == 0) {
            throw new PromoDemoTargets.NotFound("no seeded peer named '" + peer + "'");
        }
        return did;
    }

    /** On the UI thread: every fragment above the root (the main tabs) removed at once. */
    static void popToRoot() {
        if (LaunchActivity.instance == null) {
            return;
        }
        final INavigationLayout layout = LaunchActivity.instance.getActionBarLayout();
        final List<BaseFragment> stack = layout.getFragmentStack();
        for (int i = stack.size() - 1; i >= 1; i--) {
            final BaseFragment f = stack.get(i);
            if (f instanceof ChatActivity) {
                final ChatActivity chat = (ChatActivity) f;
                try {
                    chat.promoDemoClearSelection();
                    if (chat.getChatActivityEnterView() != null) {
                        chat.getChatActivityEnterView().setFieldText("");
                    }
                    chat.hideFieldPanel(false);
                } catch (Throwable e) {
                    Log.w(TAG, "popToRoot: chat cleanup", e);
                }
            }
            layout.removeFragmentFromStack(f, true);
        }
    }

    /**
     * advanced_chat_management's loop reset, as a cross-fade: an exact snapshot of the window (PixelCopy) laid over it,
     * then under it the chats named in {@code params.unarchive} back in the main list, the first two folder tabs swapped
     * back if a reorder moved the default one, the first tab selected, the undo bar hidden; after {@code params.settle}
     * (clip s, default 0.25) the snapshot fades out over {@code params.fade} (default 0.45).
     */
    private static void resetToStart(JSONObject params) {
        final float settle = params != null ? (float) params.optDouble("settle", 0.25) : 0.25f;
        final float fade = params != null ? (float) params.optDouble("fade", 0.45) : 0.45f;
        final ArrayList<String> names = new ArrayList<>();
        final org.json.JSONArray arr = params != null ? params.optJSONArray("unarchive") : null;
        for (int i = 0; arr != null && i < arr.length(); i++) {
            names.add(arr.optString(i));
        }
        final CountDownLatch shot = new CountDownLatch(1);
        final android.graphics.Bitmap[] bitmap = new android.graphics.Bitmap[1];
        ui(() -> {
            final android.app.Activity a = LaunchActivity.instance;
            final View decor = a.getWindow().getDecorView();
            bitmap[0] = android.graphics.Bitmap.createBitmap(decor.getWidth(), decor.getHeight(), android.graphics.Bitmap.Config.ARGB_8888);
            android.view.PixelCopy.request(a.getWindow(), bitmap[0], result -> shot.countDown(), new android.os.Handler(android.os.Looper.getMainLooper()));
            return null;
        });
        try {
            shot.await(3, TimeUnit.SECONDS);
        } catch (InterruptedException ignore) {
        }
        final int[] restored = {0};
        ui(() -> {
            final android.app.Activity a = LaunchActivity.instance;
            final android.view.ViewGroup decor = (android.view.ViewGroup) a.getWindow().getDecorView();
            final android.widget.ImageView cover = new android.widget.ImageView(a);
            cover.setImageBitmap(bitmap[0]);
            cover.setScaleType(android.widget.ImageView.ScaleType.FIT_XY);
            decor.addView(cover, new android.widget.FrameLayout.LayoutParams(android.widget.FrameLayout.LayoutParams.MATCH_PARENT, android.widget.FrameLayout.LayoutParams.MATCH_PARENT));
            final PromoDemoSeeder seeder = PromoDemo.getSeeder();
            final ArrayList<Long> dids = new ArrayList<>();
            for (String n : names) {
                final org.telegram.tgnet.TLRPC.InputPeer peer = seeder != null ? seeder.inputPeer(n) : null;
                if (peer != null) {
                    dids.add(org.telegram.messenger.DialogObject.getPeerDialogId(peer));
                }
            }
            if (!dids.isEmpty()) {
                MessagesController.getInstance(UserConfig.selectedAccount).addDialogToFolder(dids, 0, -1, null, 0);
                restored[0] = dids.size();
            }
            final DialogsActivity d = PromoDemoTargets.dialogs();
            if (d != null && d.promoDemoFilterTabsView() != null) {
                final org.telegram.ui.Components.FilterTabsView tabs = d.promoDemoFilterTabsView();
                if (!tabs.promoDemoFirstTabIsDefault()) {
                    tabs.promoDemoSwapFirstTwo();
                }
                tabs.selectFirstTab();
            }
            if (d != null) {
                // closing the action mode collapses the large header (search field hidden): back to the launch layout
                d.promoDemoResetToLaunchState(0);
                // again once the tab switch has put the All Chats page in front (viewPages[0] is still the old page now)
                AndroidUtilities.runOnUIThread(() -> d.promoDemoResetToLaunchState(0), PromoDemo.scaledDuration(60));
                AndroidUtilities.runOnUIThread(() -> d.promoDemoResetToLaunchState(0), PromoDemo.scaledDuration(140));
            }
            if (d != null && d.getUndoView() != null) {
                d.getUndoView().hide(false, 0);
            }
            cover.animate().alpha(0f).setStartDelay((long) (settle * 1000)).setDuration((long) (fade * 1000)) // both scaled by the device's animator scale (= timeScale)
                    .withEndAction(() -> decor.removeView(cover)).start();
            return null;
        });
        log(obj("event", "reset to start", "unarchived", restored[0]));
    }

    /**
     * animated_userpics: every chat-list row's video avatar back to its first frame, its loop counter zeroed (the app
     * stops an avatar video after 3 loops), playing — so two restarts an exact time apart give the loop seam one phase.
     */
    private static void restartAvatarVideos() {
        final int[] n = {0};
        ui(() -> {
            BaseFragment owner = null;
            if (LaunchActivity.instance != null) {
                for (BaseFragment f : LaunchActivity.instance.getActionBarLayout().getFragmentStack()) {
                    if (f instanceof org.telegram.ui.MainTabsActivity) {
                        owner = ((org.telegram.ui.MainTabsActivity) f).getDialogsActivity();
                    } else if (f instanceof DialogsActivity && owner == null) {
                        owner = f;
                    }
                }
            }
            final org.telegram.ui.Components.RecyclerListView list = owner instanceof DialogsActivity ? ((DialogsActivity) owner).promoDemoListView() : null;
            for (int i = 0; list != null && i < list.getChildCount(); i++) {
                final View child = list.getChildAt(i);
                if (child instanceof org.telegram.ui.Cells.DialogCell) {
                    final org.telegram.ui.Components.AnimatedFileDrawable a = ((org.telegram.ui.Cells.DialogCell) child).avatarImage.getAnimation();
                    if (a != null) {
                        final org.telegram.messenger.ImageReceiver ir = ((org.telegram.ui.Cells.DialogCell) child).avatarImage;
                        final android.graphics.drawable.Drawable dr = ir.getDrawable();
                        log(obj("event", "avatar state", "state", a.promoDemoState()));
                        log(obj("event", "avatar draws", "drawable", dr != null ? dr.getClass().getSimpleName() : "null", "isAnimation", dr == a,
                                "visible", ir.getVisible(), "alpha", ir.getCurrentAlpha(), "forcePreview", ir.isForcePreview(), "cellShown", child.isShown(), "cellY", child.getY(), "listShown", list.isShown(),
                                "listWindow", String.valueOf(list.getWindowVisibility())));
                        log(obj("event", "avatar video", "running", a.isRunning(), "recycled", a.isRecycled(), "bitmap", a.hasBitmap(),
                                "durationMs", a.getDurationMs(), "progressMs", a.getCurrentProgressMs(), "repeat", a.repeatCount,
                                "file", String.valueOf(a.getFilePath()), "exists", a.getFilePath() != null && a.getFilePath().exists()));
                        a.repeatCount = 0;
                        a.seekTo(0, true, true);
                        a.start();
                        if (recording && SystemClock.uptimeMillis() < t0 && n[0] == 0
                                && current != null && "animated_userpics".equals(current.feature)) {
                            PromoDemoAvatarFlight.start(child, ir);
                        }
                        n[0]++;
                    }
                }
            }
            return null;
        });
        log(obj("event", "avatar videos restarted", "count", n[0]));
        startAvatarPump();
    }

    /**
     * animated_userpics: the video avatars' frames are decoded (the drawable runs and has a bitmap) but nothing redraws
     * the chat list's cells or the chat header's avatar — every frame, the cells / header holding a running avatar video
     * are invalidated (started by restartAvatarVideos, for the rest of the run).
     */
    private static boolean avatarPumpRunning;

    private static void startAvatarPump() {
        if (avatarPumpRunning) {
            return;
        }
        avatarPumpRunning = true;
        AndroidUtilities.runOnUIThread(() -> {
            final android.view.Choreographer.FrameCallback[] cb = new android.view.Choreographer.FrameCallback[1];
            cb[0] = frameTimeNanos -> {
                try {
                    BaseFragment owner = null;
                    if (LaunchActivity.instance != null) {
                        for (BaseFragment f : LaunchActivity.instance.getActionBarLayout().getFragmentStack()) {
                            if (f instanceof org.telegram.ui.MainTabsActivity) {
                                owner = ((org.telegram.ui.MainTabsActivity) f).getDialogsActivity();
                            }
                        }
                    }
                    final org.telegram.ui.Components.RecyclerListView list = owner instanceof DialogsActivity ? ((DialogsActivity) owner).promoDemoListView() : null;
                    for (int i = 0; list != null && i < list.getChildCount(); i++) {
                        final View child = list.getChildAt(i);
                        if (child instanceof org.telegram.ui.Cells.DialogCell) {
                            final org.telegram.ui.Components.AnimatedFileDrawable a = ((org.telegram.ui.Cells.DialogCell) child).avatarImage.getAnimation();
                            if (a != null && a.isRunning()) {
                                child.invalidate();
                            }
                        }
                    }
                    final ChatActivity chat = PromoDemoTargets.chat();
                    if (chat != null && chat.getAvatarContainer() != null && chat.getAvatarContainer().getAvatarImageView() != null) {
                        final org.telegram.ui.Components.BackupImageView iv = chat.getAvatarContainer().getAvatarImageView();
                        if (iv.getImageReceiver().getAnimation() != null) {
                            iv.invalidate();
                        }
                    }
                } catch (Throwable ignore) {
                }
                android.view.Choreographer.getInstance().postFrameCallback(cb[0]);
            };
            android.view.Choreographer.getInstance().postFrameCallback(cb[0]);
        });
    }

    /**
     * animated_userpics: back to the chat list in one animated step from a screen two levels up (the profile over the
     * chat): the fragments between the root and the top one removed silently, then the top one closed with the app's
     * own animation, revealing the chat list.
     */
    static void popToRootAnimated() {
        if (LaunchActivity.instance == null) {
            return;
        }
        final INavigationLayout layout = LaunchActivity.instance.getActionBarLayout();
        final List<BaseFragment> stack = layout.getFragmentStack();
        for (int i = stack.size() - 2; i >= 1; i--) {
            layout.removeFragmentFromStack(stack.get(i), true);
        }
        if (stack.size() > 1) {
            layout.closeLastFragment(true);
        }
    }

    /** On the UI thread: the main tabs' tab by name (chats, settings, profile). */
    static void selectTab(String name) {
        final BaseFragment last = LaunchActivity.getLastFragment();
        if (last instanceof MainTabsActivity) {
            ((MainTabsActivity) last).promoDemoSelectTab(name);
        }
    }

    /**
     * The warm-up's reset: popups and dialogs dismissed, pending sends confirmed and every message sent during the
     * warm-up deleted (the chat list row shows the seeded preview again), drafts cleared, every screen above the main
     * tabs removed, the chat list pinned into its launch layout. The start screen is opened again by positionStart().
     */
    private void resetToStart() throws Exception {
        log(obj("event", "reset"));
        PromoDemoVideoChat.reset(); // emoji_status (DECISIONS 60): a video chat the warm-up left open is left, its screen gone
        PromoDemoDownloads.reset(); // faster_download: the files undownloaded again
        PromoDemoTranslations.reset(); // translations: the chats untranslated, their target language the default
        ui(() -> {
            PromoDemoBanner.hide(false);
            return null;
        });
        ui(() -> {
            PromoDemoWindows.dismissAll();
            return null;
        });
        confirmAll();
        settle(0.5);
        final Map<Long, ArrayList<Integer>> sent;
        synchronized (sentIds) {
            sent = new HashMap<>(sentIds);
            sentIds.clear();
        }
        ui(() -> {
            final MessagesController mc = MessagesController.getInstance(UserConfig.selectedAccount);
            for (Map.Entry<Long, ArrayList<Integer>> e : sent.entrySet()) {
                mc.deleteMessages(new ArrayList<>(e.getValue()), null, null, e.getKey(), 0, false, 0);
                log(obj("event", "reset delete", "dialog", e.getKey(), "ids", String.valueOf(e.getValue())));
            }
            PromoDemoBots.restoreManagedChats(); // business_bots: a Stop in the warm-up paused the bot
            popToRoot();
            final MediaDataController md = MediaDataController.getInstance(UserConfig.selectedAccount);
            for (TLRPC.Dialog d : mc.getAllDialogs()) {
                md.cleanDraft(d.id, 0, false);
            }
            selectTab("chats");
            final DialogsActivity dialogs = PromoDemoTargets.dialogs();
            if (dialogs != null) {
                dialogs.promoDemoResetToLaunchState(0);
            }
            return null;
        });
        settle(0.8);
    }

    // ---------------------------------------------------------------- commands and sends

    private void command(String name, JSONObject params) throws Exception {
        if (name == null) {
            throw new PromoDemoTargets.NotFound("command needs a name");
        }
        switch (name) {
            case "confirmSentMessages":
                confirmAll();
                break;
            case "logGeometry":
                ui(() -> {
                    logGeometry(params != null ? params.optString("tag", "") : "");
                    return null;
                });
                break;
            case "clearSelection":
                ui(() -> {
                    final ChatActivity c = PromoDemoTargets.chat();
                    if (c != null) {
                        c.promoDemoClearSelection();
                    }
                    return null;
                });
                break;
            case "closeMenu":
                // saved_tags (warm-up): the message's context menu closed as an outside touch does (the dim goes too)
                ui(() -> {
                    final ChatActivity c = PromoDemoTargets.chat();
                    if (c != null) {
                        c.closeMenu();
                    }
                    return null;
                });
                break;
            case "closePopups":
                ui(() -> {
                    PromoDemoWindows.dismissAll();
                    return null;
                });
                break;
            case "popupShowsRestrictedItemsOnce":
                PromoDemoNoForwards.popupShowsAll = true;
                break;
            case "redHighlight":
                ui(() -> {
                    PromoDemoNoForwards.highlight(params);
                    return null;
                });
                break;
            case "removeRestrictedItems":
                ui(() -> {
                    PromoDemoNoForwards.remove(params);
                    return null;
                });
                break;
            case "hideMessages":
            case "showMessages":
                ui(() -> {
                    PromoDemoNoForwards.setMessagesHidden("hideMessages".equals(name));
                    return null;
                });
                break;
            case "resetNoForwards":
                ui(() -> {
                    PromoDemoNoForwards.reset();
                    return null;
                });
                break;
            case "pinChatList":
            case "prepare":
                ui(() -> {
                    final DialogsActivity d = PromoDemoTargets.dialogs();
                    if (d != null) {
                        d.promoDemoResetToLaunchState(0);
                    }
                    return null;
                });
                break;
            case "quietComposer":
                ui(() -> {
                    PromoDemoRollIn.quietComposer(PromoDemoTargets.chat());
                    return null;
                });
                break;
            case "injectMessage":
                // the reply's insertion (and the rows it pushes) start within ~2 clip frames; 0.25 clip s of margin
                insertArmedUntil = SystemClock.uptimeMillis() + PromoDemo.scaledDuration(250);
                injectMessage(params);
                break;
            case "remoteTodoCompletion":
                PromoDemoTodo.remoteCompletion(params);
                break;
            case "setActivity":
                PromoDemoVoice.setActivity(params);
                break;
            case "addReaction":
                PromoDemoVoice.addReaction(params);
                break;
            case "addReactions":
                PromoDemoReactions.add(params);
                break;
            case "studioIn":
            case "studioOut":
            case "resetPeerColors":
                PromoDemoPeerColors.command(name, params);
                break;
            case "setEmojiStatus":
                PromoDemoEmojiStatus.command(params);
                break;
            case "videoChatSetup":
                // emoji_status (DECISIONS 60): the group's staged offline video chat (its bar, what Join opens) -
                // PromoDemoVideoChat; its bursts and ending ride on statusBurst {where: "call"} / statusReturn {source: "call"}
                PromoDemoVideoChat.command(name, params);
                break;
            case "statusQuietReset":
            case "statusBurst":
            case "statusReturn":
                // emoji_status (stage 2, DECISIONS 59 / 14 / 4): statuses cleared without the swap (the chat list's rows
                // re-read even while it is paused), the app's status-set burst on a chat-list / member row, the ending
                // (a picture of the screen slides off the rebuilt start screen) - PromoDemoEmojiStatusStage2
                PromoDemoEmojiStatusStage2.command(name, params);
                break;
            case "recordStartTops":
                // more_upload (no warm-up): the start position's bubble tops recorded again once the lead has typed the
                // draft (the composer grew), so a rewind scroll to an unlaid message lands where t0 had it
                ui(() -> {
                    recordStartTops();
                    return null;
                });
                break;
            case "openAppearance":
            case "openPeerGifts":
            case "openResale":
            case "resetStartScroll":
            case "popToStart":
                PromoDemoGifts.command(name, params);
                break;
            case "resetReactions":
                PromoDemoReactions.reset(params);
                break;
            case "playMessageEffect":
                PromoDemoMessageEffects.play(params);
                break;
            case "pinPackEmoji": {
                // infinite_reactions (stage 3): the reaction panel's pack emoji decoded before the panel opens (PromoDemoEmoji.pinPacks)
                final org.json.JSONArray names = params != null ? params.optJSONArray("packs") : null;
                final Integer held = ui(() -> PromoDemoEmoji.pinPacks(names));
                log(obj("event", "pinPackEmoji", "held", held));
                break;
            }
            case "fadeEmojiEffects": {
                // wallpapers (stage 3): the chat's running full-screen effects fade out over params.ms clip ms (the loop's reset)
                final float ms = params != null ? (float) params.optDouble("ms", 300) : 300f;
                ui(() -> {
                    final ChatActivity chat = PromoDemoTargets.chat();
                    if (chat != null && chat.emojiAnimationsOverlay != null) {
                        chat.emojiAnimationsOverlay.promoDemoFadeOut(ms);
                    }
                    return null;
                });
                break;
            }
            case "deleteSent":
                deleteSent(params);
                break;
            case "startDownload":
                PromoDemoDownloads.startDownload(params);
                break;
            case "restartDownload":
                PromoDemoDownloads.restartDownload(params);
                break;
            case "pinEffectIcons": {
                // effects (stage 2, DECISIONS 46): the effect panel's icons decoded in the lead (PromoDemoMessageEffects.pinIcons)
                final Integer held = ui(PromoDemoMessageEffects::pinIcons);
                log(obj("event", "effect icons pinned", "count", held));
                break;
            }
            case "aiBurst":
                // ai_compose (stage 2, DECISIONS 43): arm the burst around ✨ (PromoDemoAiStream; plays at the button's next pop)
                PromoDemoAiStream.armBurst(params);
                break;
            case "clearChat":
                clearChat(params);
                break;
            case "starFlight": {
                // profile_badge (stage 2, DECISIONS 33): the 3D star between the row's and the header's Premium badges,
                // from the transition's first moving frame (params: kind "push" | "pop", row, track, dir)
                final JSONObject starParams = params != null ? params : new JSONObject();
                final String armed = ui(() -> PromoDemoStarFlight.start(starParams));
                log(obj("event", "starFlight armed", "detail", armed));
                break;
            }
            case "splitClearChat": {
                // away_message (stage 2): the messages leave sideways while the chat is cleared under them
                final ChatActivity splitChat = ui(PromoDemoTargets::chat);
                if (splitChat == null) {
                    throw new PromoDemoTargets.NotFound("splitClearChat: no chat is open (" + ui(PromoDemoTargets::screen) + ")");
                }
                final Integer left = ui(() -> PromoDemoSplitClear.start(splitChat, params));
                log(obj("event", "split", "messages", left));
                clearChat(params);
                break;
            }
            case "restartCustomEmoji": {
                // animated_emoji: every animated (custom) emoji in the chat's visible cells — a big emoji message's and the
                // inline ones of the texts — set to params.frame at once (the loop's phase: at -0.5 s and in the rewind)
                final int frame = params != null ? params.optInt("frame", 0) : 0;
                // wallpapers (stage 3): params.skipStickers leaves the cells' big sticker / emoji to a playSticker driver
                final boolean skipStickers = params != null && params.optBoolean("skipStickers", false);
                final int[] count = {0};
                ui(() -> {
                    final ChatActivity chat = PromoDemoTargets.chat();
                    final org.telegram.ui.Components.RecyclerListView list = chat != null ? chat.getChatListView() : null;
                    final java.util.HashSet<RLottieDrawable> done = new java.util.HashSet<>();
                    for (int i = 0; list != null && i < list.getChildCount(); i++) {
                        if (!(list.getChildAt(i) instanceof org.telegram.ui.Cells.ChatMessageCell)) {
                            continue;
                        }
                        final org.telegram.ui.Cells.ChatMessageCell cell = (org.telegram.ui.Cells.ChatMessageCell) list.getChildAt(i);
                        final RLottieDrawable big = cell.getPhotoImage() != null ? cell.getPhotoImage().getLottieAnimation() : null;
                        if (big != null && !skipStickers && done.add(big)) {
                            big.setCurrentFrame(Math.min(frame, Math.max(0, big.getFramesCount() - 1)), false, true);
                        }
                        if (cell.animatedEmojiStack != null) {
                            for (org.telegram.ui.Components.AnimatedEmojiSpan.AnimatedEmojiHolder h : cell.animatedEmojiStack.holders) {
                                final RLottieDrawable d = h != null && h.drawable != null && h.drawable.getImageReceiver() != null ? h.drawable.getImageReceiver().getLottieAnimation() : null;
                                if (d != null && done.add(d)) {
                                    d.setCurrentFrame(Math.min(frame, Math.max(0, d.getFramesCount() - 1)), false, true);
                                }
                            }
                        }
                    }
                    // folder_tags (stage 2): the chat list title's emoji status too
                    final DialogsActivity dialogs = PromoDemoTargets.dialogs();
                    final android.graphics.drawable.Drawable sd = dialogs != null && dialogs.promoDemoStatusDrawable() != null ? dialogs.promoDemoStatusDrawable().getDrawable() : null;
                    if (sd instanceof org.telegram.ui.Components.AnimatedEmojiDrawable && ((org.telegram.ui.Components.AnimatedEmojiDrawable) sd).getImageReceiver() != null) {
                        final org.telegram.messenger.ImageReceiver ir = ((org.telegram.ui.Components.AnimatedEmojiDrawable) sd).getImageReceiver();
                        final RLottieDrawable d = ir.getLottieAnimation();
                        if (d != null && done.add(d)) {
                            d.setCurrentFrame(Math.min(frame, Math.max(0, d.getFramesCount() - 1)), false, true);
                            ir.setAutoRepeatCount(-1);
                            ir.setAllowStartLottieAnimation(true);
                            ir.startAnimation();
                        }
                    }
                    count[0] = done.size();
                    return null;
                });
                log(obj("event", "custom emoji restarted", "frame", frame, "drawables", count[0]));
                break;
            }
            case "emojiPanelToPack": {
                // animated_emoji: the opened emoji panel shows pack params.pack at once (Android lists the standard emoji first)
                final String pack = params != null ? params.optString("pack", "") : "";
                boolean ok = false;
                for (int attempt = 0; attempt < 60 && !ok; attempt++) {
                    // the panel is built and laid out a few frames after the emoji button's tap
                    ok = Boolean.TRUE.equals(ui(() -> {
                        final ChatActivity chat = PromoDemoTargets.chat();
                        final org.telegram.ui.Components.EmojiView ev = chat != null && chat.getChatActivityEnterView() != null ? chat.getChatActivityEnterView().getEmojiView() : null;
                        return ev != null && ev.promoDemoJumpToPack(pack);
                    }));
                    if (!ok) {
                        SystemClock.sleep(Math.max(4, (long) (8 * PromoDemo.timeScale())));
                    }
                }
                if (!ok) {
                    throw new PromoDemoTargets.NotFound("emojiPanelToPack: no emoji panel with pack '" + pack + "'");
                }
                log(obj("event", "emoji panel at pack", "pack", pack));
                break;
            }
            case "openKeyboard":
                // animated_emoji (script "keyboard": true): the composer focused with the soft keyboard up, no caret
                ui(() -> {
                    final ChatActivity chat = PromoDemoTargets.chat();
                    final org.telegram.ui.Components.ChatActivityEnterView enter = chat != null ? chat.getChatActivityEnterView() : null;
                    if (enter == null || enter.getEditField() == null) {
                        throw new PromoDemoTargets.NotFound("openKeyboard: no composer on screen");
                    }
                    PromoDemoEmoji.prepareKeyboard(enter);
                    enter.getEditField().setShowSoftInputOnFocus(true);
                    enter.openKeyboard();
                    enter.getEditField().setCursorVisible(false);
                    return null;
                });
                log(obj("event", "keyboard opened"));
                break;
            case "restartAvatarVideos":
                restartAvatarVideos();
                break;
            case "armTabReorder":
                ui(() -> {
                    final DialogsActivity d = PromoDemoTargets.dialogs();
                    if (d == null || d.promoDemoFilterTabsView() == null) {
                        throw new PromoDemoTargets.NotFound("armTabReorder: no folder tabs on screen");
                    }
                    d.promoDemoFilterTabsView().promoDemoArmReorder();
                    return null;
                });
                log(obj("event", "tab reorder armed"));
                break;
            case "archiveFly":
            case "unarchiveFly": {
                // advanced_chat_management (stage 2, DECISIONS 35): the rows fly as cards into the Archived Chats row (the
                // chats archived at takeoff), or back out of it into their rows (unarchived as they land)
                final boolean back = "unarchiveFly".equals(name);
                final String line = ui(() -> PromoDemoArchiveFly.start(params, back));
                log(obj("event", line));
                break;
            }
            case "dragTab": {
                // advanced_chat_management (stage 2, DECISIONS 35): a folder tab carried to its neighbour's slot as an
                // opaque 1.5x pill, no finger (no ring, DECISIONS 7); params from / onto (labels, "@Key" string keys),
                // duration (clip s), select: "onto" (the neighbour's page slides in), "dragged" (the dragged tab's page,
                // from the side it moves to) or "none"
                final String from = PromoDemoTargets.label(params != null ? params.optString("from", "@FilterAllChats") : "@FilterAllChats");
                final String onto = PromoDemoTargets.label(params != null ? params.optString("onto", "") : "");
                final float duration = params != null ? (float) params.optDouble("duration", 0.667) : 0.667f;
                final String select = params != null ? params.optString("select", "none") : "none";
                final int[] positions = ui(() -> {
                    final DialogsActivity d = PromoDemoTargets.dialogs();
                    final org.telegram.ui.Components.FilterTabsView tabs = d != null ? d.promoDemoFilterTabsView() : null;
                    if (tabs == null) {
                        throw new PromoDemoTargets.NotFound("dragTab: no folder tabs on screen");
                    }
                    int f = -1, o = -1;
                    for (int i = 0; i < tabs.promoDemoTabCount(); i++) {
                        if (f < 0 && PromoDemoTargets.same(tabs.promoDemoTabTitle(i), from)) {
                            f = i;
                        } else if (o < 0 && PromoDemoTargets.same(tabs.promoDemoTabTitle(i), onto)) {
                            o = i;
                        }
                    }
                    if (f < 0 || o < 0) {
                        throw new PromoDemoTargets.NotFound("dragTab: no tab '" + from + "' or '" + onto + "'");
                    }
                    final int mode = "onto".equals(select) ? 1 : "dragged".equals(select) ? 2 : 0;
                    if (!tabs.promoDemoDragTab(f, o, duration, mode, () -> log(obj("event", "dragTab dropped", "from", from, "onto", onto)))) {
                        throw new PromoDemoTargets.NotFound("dragTab: tab views of '" + from + "' / '" + onto + "' not laid out");
                    }
                    return new int[]{f, o};
                });
                log(obj("event", "dragTab", "from", from, "onto", onto, "fromPos", positions[0], "ontoPos", positions[1], "select", select, "duration", duration));
                break;
            }
            case "animateListUpdates": {
                final boolean on = params == null || params.optBoolean("on", true);
                DialogsActivity.promoDemoAnimateListUpdates = on;
                log(obj("event", "animate list updates", "on", on));
                break;
            }
            case "restartHeaderLottie":
            case "parkHeaderLottie": {
                // business_links: the Links to Chat header animation (frame 0 of biz_links is empty: start from frame 1)
                final boolean play = "restartHeaderLottie".equals(name);
                final int frame = params != null ? params.optInt("frame", params.optInt("fromFrame", 1)) : 1;
                org.telegram.ui.Components.TopViewCell.promoDemoParkedFrame = play ? -1 : frame;
                ui(() -> {
                    final org.telegram.ui.Components.BackupImageView view = businessLinksHeaderView();
                    final org.telegram.ui.Components.RLottieDrawable lottie = view != null && view.isAttachedToWindow() ? view.getImageReceiver().getLottieAnimation() : null;
                    if (lottie == null) {
                        if (play) {
                            throw new PromoDemoTargets.NotFound(name + ": no Links to Chat header on screen");
                        }
                        // the list is under another screen: its header cell may be bound anew when it comes back, and that
                        // cell starts its animation on attach (autoRepeat 2) — catch it as soon as it is there
                        parkWhenLoaded(frame, android.os.SystemClock.uptimeMillis() + 4000);
                        return null;
                    }
                    // parked: it must not start again when the list comes back on screen (the end of the loop is still)
                    view.getImageReceiver().setAllowStartLottieAnimation(play);
                    lottie.stop();
                    if (play) {
                        lottie.setCurrentFrame(frame, false, true); // (a reset frame sets the animation running)
                        lottie.setAutoRepeat(0);
                        lottie.start();
                    } else {
                        lottie.setCurrentFrame(frame, false, false);
                        lottie.stop();
                    }
                    return null;
                });
                log(obj("event", name, "frame", frame));
                break;
            }
            case "openWebsite": {
                final String url = params != null ? params.optString("url", null) : null;
                ui(() -> {
                    org.telegram.messenger.browser.Browser.openInTelegramBrowser(LaunchActivity.instance, url, null);
                    return null;
                });
                log(obj("event", "website opened", "url", url));
                break;
            }
            case "webEval": {
                // business_links: a script on the in-app browser's page (e.g. promoStart(): the button's own timeline)
                final String js = params != null ? params.optString("js", "") : "";
                final boolean[] ran = {false};
                ui(() -> {
                    final android.webkit.WebView wv = PromoDemoTargets.currentWebView();
                    if (wv != null) {
                        wv.evaluateJavascript(js, null);
                        ran[0] = true;
                    }
                    return null;
                });
                if (!ran[0]) {
                    throw new PromoDemoTargets.NotFound("webEval: no web page on screen");
                }
                PromoDemoTargets.measureWeb(params != null ? params.optString("measure", "#cta") : "#cta");
                log(obj("event", "web script", "js", js));
                break;
            }
            case "forgetNewLink": {
                final int[] n = {0};
                ui(() -> {
                    final java.util.ArrayList<org.telegram.tgnet.tl.TL_account.TL_businessChatLink> links =
                            org.telegram.ui.Business.BusinessLinksController.getInstance(UserConfig.selectedAccount).links;
                    for (int i = links.size() - 1; i >= 0; i--) {
                        if (PromoDemoBusinessLinks.isHidden(links.get(i))) {
                            links.remove(i);
                            n[0]++;
                        }
                    }
                    return null;
                });
                log(obj("event", "new link forgotten", "removed", n[0]));
                break;
            }
            case "closeWebTabs": {
                ui(() -> {
                    final org.telegram.ui.ActionBar.BottomSheetTabs tabs = LaunchActivity.instance != null ? LaunchActivity.instance.getBottomSheetTabs() : null;
                    if (tabs != null) {
                        tabs.removeAll();
                    }
                    return null;
                });
                log(obj("event", "web tabs closed"));
                break;
            }
            case "backToLinks": {
                // business_links: from the customer's chat straight back to the Links to Chat list with the app's own pop
                ui(() -> {
                    final List<BaseFragment> stack = LaunchActivity.instance.getActionBarLayout().getFragmentStack();
                    final BaseFragment top = stack.isEmpty() ? null : stack.get(stack.size() - 1);
                    for (int i = stack.size() - 2; i >= 0; i--) {
                        final BaseFragment f = stack.get(i);
                        if (f instanceof org.telegram.ui.Business.BusinessLinksActivity) {
                            break;
                        }
                        f.removeSelfFromStack();
                    }
                    if (top != null) {
                        top.finishFragment(true);
                    }
                    return null;
                });
                log(obj("event", "back to links"));
                break;
            }
            case "deliver":
                deliver(params);
                break;
            case "dismissEffectPicker":
                ui(() -> {
                    final org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow picker =
                        PromoDemoWindows.topOwner(org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow.class);
                    if (picker != null && !picker.transition) {
                        picker.dismiss();
                    }
                    return null;
                });
                break;
            case "slideReset":
                slideReset(params);
                break;
            case "returnToStart":
                returnToStart(params);
                break;
            case "restartIntroSticker":
                ui(() -> {
                    final ChatActivity c = PromoDemoTargets.chat();
                    final View g = c != null ? c.promoDemoGreetingsView() : null;
                    final org.telegram.ui.Components.RLottieDrawable lottie = g instanceof org.telegram.ui.Components.ChatGreetingsView
                            ? ((org.telegram.ui.Components.ChatGreetingsView) g).stickerToSendView.getImageReceiver().getLottieAnimation() : null;
                    if (lottie == null) {
                        throw new PromoDemoTargets.NotFound("restartIntroSticker: no intro sticker playing");
                    }
                    lottie.setCurrentFrame(params != null ? params.optInt("frame", 0) : 0, false, true);
                    lottie.start();
                    return null;
                });
                log(obj("event", "intro sticker restarted"));
                break;
            case "resetToStart":
                resetToStart(params);
                break;
            case "popToRoot":
                ui(() -> {
                    popToRootAnimated();
                    return null;
                });
                break;
            case "deliverIncomingMessage":
                deliverIncomingMessage(params);
                break;
            case "richEditorArmPhoto":
            case "richEditorArmTable":
            case "richEditorFocus":
            case "richEditorInsert":
            case "richEditorSend":
                // rich_formatting: the article editor driven from the seeded article's blocks (PromoDemoRichEditor)
                PromoDemoRichEditor.command(name, params);
                break;
            case "scrollReactionPanel": {
                // infinite_reactions: the expanded reaction panel scrolls to the section params.section (params.duration clip s)
                final String section = params != null ? params.optString("section", "") : "";
                final int ms = (int) PromoDemo.scaledDuration((long) ((params != null ? params.optDouble("duration", 0.5) : 0.5) * 1000));
                final boolean ok = ui(() -> {
                    final org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow w = org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow.promoDemoCurrent != null
                            ? org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow.promoDemoCurrent.get() : null;
                    org.telegram.ui.SelectAnimatedEmojiDialog d = w != null && w.isShowing() ? w.getSelectAnimatedEmojiDialog() : null;
                    if (d == null && org.telegram.ui.SelectAnimatedEmojiDialog.promoDemoLast != null) {
                        d = org.telegram.ui.SelectAnimatedEmojiDialog.promoDemoLast.get(); // emoji_status: the status picker
                    }
                    return d != null && d.promoDemoScrollToSection(section, ms);
                });
                log(obj("event", "scrollReactionPanel", "section", section, "ok", ok));
                break;
            }
            case "resetWallpaperChat":
                // wallpapers: the chat's own wallpaper removed (the reset; with deleteSent for the service message)
                // stage 2 (DECISIONS 56): params.fadeMs — the background cross-fades back on the demo clock
                PromoDemoWallpapers.resetChat(dialogId(params != null ? params.optString("peer", null) : null), params);
                log(obj("event", "resetWallpaperChat"));
                break;
            case "unlockApply": {
                // wallpapers (stage 2, DECISIONS 56): the lock on "Apply for Me and …" opens and turns to dust, the label
                // re-centres (PromoDemoWallpaperUnlock; profile "wallpaperUnlock": {"lock": true})
                final String unlocked = ui(() -> PromoDemoWallpaperUnlock.start(params));
                log(obj("event", "unlockApply", "detail", unlocked));
                break;
            }
            case "wallpaperMark": {
                // wallpapers (stage 2): the chat's message positions at t 0, for the reset's scroll back
                final Integer marked = ui(PromoDemoWallpapers::markStart);
                log(obj("event", "wallpaperMark", "cells", marked));
                break;
            }
            case "wallpaperScrollBack": {
                // wallpapers (stage 2, DECISIONS 56 / 4): the list scrolls back to the t-0 positions (params.duration,
                // params.curve; the session's rows leave below listClipBottom, deleteSent removes them afterwards)
                final Integer scrolled = ui(() -> PromoDemoWallpapers.scrollBack(params));
                log(obj("event", "wallpaperScrollBack", "dyPx", scrolled));
                break;
            }
            case "preloadGallery":
                // wallpapers: the gallery's albums loaded before the attach sheet opens (its grid is then full at once)
                org.telegram.messenger.MediaController.loadGalleryPhotosAlbums(0);
                log(obj("event", "preloadGallery"));
                break;
            case "selectTheme": {
                // wallpapers: the theme sheet's carousel steps to the theme with params.emoticon (no finger, as the old clip)
                final String emoticon = params != null ? params.optString("emoticon", "") : "";
                final boolean ok = ui(() -> {
                    final org.telegram.ui.Components.ChatThemeBottomSheet sheet = org.telegram.ui.Components.ChatThemeBottomSheet.promoDemoCurrent != null ? org.telegram.ui.Components.ChatThemeBottomSheet.promoDemoCurrent.get() : null;
                    return sheet != null && sheet.promoDemoSelect(emoticon);
                });
                log(obj("event", "selectTheme", "emoticon", emoticon, "ok", ok));
                break;
            }
            case "revealLastSeen":
                // last_seen: a contact's "last seen at <time>" (params.peer, time) or back to "recently" (params.hidden)
                PromoDemoLastSeen.reveal(params);
                break;
            case "setRequirement":
                // message_privacy: a contact's requirement to message them changes (params.peer, premium, stars)
                PromoDemoMessagePrivacy.setRequirement(params);
                break;
            case "resetTranslation": {
                // translations: a chat (params.peer) untranslated again, at once (it may be covered by another screen)
                final long did = dialogId(params != null ? params.optString("peer", null) : null);
                ui(() -> {
                    PromoDemoTranslations.resetDialog(did);
                    return null;
                });
                log(obj("event", "resetTranslation", "dialog", did));
                break;
            }
            case "pop": {
                // translations: the top screen popped with its animation, no back-button press; params.repin
                // {toMessage, topOffset}: the chat underneath keeps that message's bubble top there from its first frame
                // (its bubbles may have changed height while it was covered)
                final JSONObject repin = params != null ? params.optJSONObject("repin") : null;
                ui(() -> {
                    if (LaunchActivity.instance == null) {
                        return null;
                    }
                    PromoDemoWindows.dismissAll(); // a popup left open must not stay over the screen underneath
                    final List<BaseFragment> stack = LaunchActivity.instance.getActionBarLayout().getFragmentStack();
                    final BaseFragment under = stack.size() >= 2 ? stack.get(stack.size() - 2) : null;
                    if (repin != null && under instanceof ChatActivity) {
                        repinChat((ChatActivity) under, repin.optInt("toMessage", 0), (float) repin.optDouble("topOffset", 0));
                    }
                    LaunchActivity.instance.getActionBarLayout().closeLastFragment(true);
                    return null;
                });
                break;
            }
            default:
                throw new PromoDemoTargets.NotFound("unknown command '" + name + "' (confirmSentMessages, logGeometry, clearSelection, closePopups, pinChatList, quietComposer, injectMessage, clearChat, playGreetingSticker, restartAvatarVideos, popToRoot, armTabReorder, animateListUpdates, resetToStart)");
        }
    }

    /**
     * An incoming text message from a seeded user, delivered as the server's updateShortMessage would be (the open chat
     * inserts it with its own animation, the list scrolls): {@code params.from} = the peer's name, {@code params.text}
     * with {@code **bold**} spans, {@code params.dateOffset} seconds added to the current time. The id is remembered
     * with the sent messages, so the warm-up reset and {@code clearChat} delete it.
     */
    private static void injectMessage(JSONObject params) {
        if (params == null || !params.has("from") || !params.has("text")) {
            throw new PromoDemoTargets.NotFound("injectMessage needs params.from and params.text");
        }
        final String from = params.optString("from");
        final long uid = dialogId(from);
        if (uid <= 0) {
            throw new PromoDemoTargets.NotFound("injectMessage: '" + from + "' is not a seeded user");
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (seeder == null) {
            throw new PromoDemoTargets.NotFound("injectMessage: nothing seeded");
        }
        final ArrayList<TLRPC.MessageEntity> entities = new ArrayList<>();
        final String text = parseBold(params.optString("text"), entities);
        final TLRPC.TL_updateShortMessage u = new TLRPC.TL_updateShortMessage();
        u.id = seeder.allocateMessageId();
        u.user_id = uid;
        u.message = text;
        u.entities = entities;
        u.date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime() + params.optInt("dateOffset", 0);
        u.flags = entities.isEmpty() ? 0 : 128; // entities (flag 7)
        rememberSent(uid, u.id);
        final MessagesStorage storage = MessagesStorage.getInstance(UserConfig.selectedAccount);
        Utilities.stageQueue.postRunnable(() -> {
            u.pts = storage.getLastPtsValue() + 1; // right after the sent message's own pts has been applied
            u.pts_count = 1;
            MessagesController.getInstance(UserConfig.selectedAccount).processUpdates(u, false);
        });
        log(obj("event", "message injected", "dialog", uid, "id", u.id, "chars", text.length(), "entities", entities.size()));
    }

    /**
     * business_bots: arrival {@code params.message} of the profile's "arrivals" (PromoDemoBots.arrival) delivered as the
     * server's updateNewMessage batch: the open chat inserts it (an album as one group) with its own animation. The ids
     * are remembered with the sent messages, so the warm-up reset deletes them.
     */
    /**
     * translations: an incoming text in a seeded chat (params.peer, from params.from, params.text), stored read as the
     * chat's newest message (an unread one would open the chat at the "Unread messages" header), and with
     * params.banner the demo's in-app notification card for it.
     */
    private static void deliverIncomingMessage(JSONObject params) {
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (params == null || seeder == null) {
            throw new PromoDemoTargets.NotFound("deliverIncomingMessage needs params {peer, from, text}");
        }
        final long did = dialogId(params.optString("peer", null));
        final TLRPC.User sender = params.has("from") ? seeder.user(params.optString("from")) : null;
        final int date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime();
        final TLRPC.TL_message m = new TLRPC.TL_message();
        m.id = seeder.allocateMessageId();
        m.date = date;
        if (did < 0) {
            final TLRPC.TL_peerChat to = new TLRPC.TL_peerChat();
            to.chat_id = -did;
            m.peer_id = to;
        } else {
            final TLRPC.TL_peerUser to = new TLRPC.TL_peerUser();
            to.user_id = did;
            m.peer_id = to;
        }
        if (sender != null) {
            final TLRPC.TL_peerUser from = new TLRPC.TL_peerUser();
            from.user_id = sender.id;
            m.from_id = from;
            m.flags |= 256;
        }
        m.message = params.optString("text", "");
        m.media = new TLRPC.TL_messageMediaEmpty();
        m.unread = false;
        if (params.optJSONObject("translations") != null) {
            PromoDemoTranslations.register(did, m.id, params.optJSONObject("translations"));
        }
        final TLRPC.TL_updates updates = new TLRPC.TL_updates();
        if (sender != null) {
            updates.users.add(sender);
        }
        updates.date = date;
        final org.telegram.tgnet.tl.TL_update.TL_updateNewMessage u = new org.telegram.tgnet.tl.TL_update.TL_updateNewMessage();
        u.message = m;
        u.pts_count = 1;
        updates.updates.add(u);
        final org.telegram.tgnet.tl.TL_update.TL_updateReadHistoryInbox read = new org.telegram.tgnet.tl.TL_update.TL_updateReadHistoryInbox();
        read.peer = m.peer_id;
        read.max_id = m.id;
        read.pts_count = 1;
        updates.updates.add(read);
        rememberSent(did, m.id);
        final MessagesStorage storage = MessagesStorage.getInstance(UserConfig.selectedAccount);
        Utilities.stageQueue.postRunnable(() -> {
            int pts = storage.getLastPtsValue();
            u.pts = ++pts;
            read.pts = ++pts;
            MessagesController.getInstance(UserConfig.selectedAccount).processUpdates(updates, false);
        });
        if (params.optBoolean("banner", true)) {
            final TLRPC.Chat chat = MessagesController.getInstance(UserConfig.selectedAccount).getChat(-did);
            final String title = chat != null ? chat.title : sender != null ? org.telegram.messenger.UserObject.getUserName(sender) : "";
            final String body = (did < 0 && sender != null ? org.telegram.messenger.UserObject.getFirstName(sender) + ": " : "") + m.message;
            ui(() -> {
                PromoDemoBanner.show(did, title, body);
                return null;
            });
        }
        log(obj("event", "deliverIncomingMessage", "dialog", did, "id", m.id));
    }

    /** message_privacy: the RecyclerListView row under a window point clicked without a touch. On the UI thread. */
    /**
     * message_privacy: the deepest clickable view under (x, y) of root (a dialog's window) clicked without a touch (no
     * ripple fading over the next frames).
     */
    /** A view of another window than the fragment's (a dialog). */
    private static boolean isOtherWindow(View root) {
        final BaseFragment f = PromoDemoTargets.fragment();
        final View main = f != null ? f.getFragmentView() : null;
        return root != null && main != null && main.getRootView() != root.getRootView();
    }

    private static boolean clickViewAt(View root, float x, float y) {
        if (root == null) {
            return false;
        }
        final List<View> hits = new ArrayList<>();
        PromoDemoTargets.collect(root, hits, v -> {
            if (!v.isShown() || !v.isClickable()) {
                return false;
            }
            final int[] loc = new int[2];
            v.getLocationInWindow(loc);
            return x >= loc[0] && x < loc[0] + v.getWidth() && y >= loc[1] && y < loc[1] + v.getHeight();
        });
        View best = null;
        long bestArea = Long.MAX_VALUE;
        for (View v : hits) {
            final long area = (long) v.getWidth() * v.getHeight();
            if (area < bestArea) {
                best = v;
                bestArea = area;
            }
        }
        return best != null && best.performClick();
    }

    private static boolean clickListRowAt(float x, float y) {
        final BaseFragment f = PromoDemoTargets.fragment();
        final View root = f != null ? f.getFragmentView() : null;
        if (root == null) {
            return false;
        }
        final List<View> lists = new ArrayList<>();
        PromoDemoTargets.collect(root, lists, v -> v instanceof org.telegram.ui.Components.RecyclerListView && v.isShown());
        for (View v : lists) {
            final int[] loc = new int[2];
            v.getLocationInWindow(loc);
            if (x >= loc[0] && x < loc[0] + v.getWidth() && y >= loc[1] && y < loc[1] + v.getHeight()) {
                if (((org.telegram.ui.Components.RecyclerListView) v).promoDemoClickAt(x - loc[0], y - loc[1])) {
                    return true;
                }
            }
        }
        return false;
    }

    /**
     * translations: on its next pre-draw passes, chat's message n (from the newest) is scrolled so its bubble's top is at
     * yDp of the window (a covered chat re-attached by a pop: the frame that would show it elsewhere is skipped).
     */
    private static void repinChat(ChatActivity chat, int n, float yDp) {
        final RecyclerView list = chat.getChatListView();
        if (list == null) {
            return;
        }
        final org.telegram.messenger.MessageObject m = PromoDemoTargets.message(chat, n, null, "message[" + n + "]");
        list.getViewTreeObserver().addOnPreDrawListener(new android.view.ViewTreeObserver.OnPreDrawListener() {
            int passes;
            @Override
            public boolean onPreDraw() {
                boolean draw = true;
                final org.telegram.ui.Cells.ChatMessageCell cell = anyCellOf(chat, m);
                if (cell != null) {
                    final int[] loc = new int[2];
                    list.getLocationInWindow(loc);
                    final float dy = loc[1] + cell.getY() + cell.getBackgroundDrawableTop() - AndroidUtilities.dpf2(yDp);
                    if (Math.abs(dy) >= 1) {
                        list.scrollBy(0, Math.round(dy));
                        draw = false;
                    }
                    if (passes == 0 || !draw) {
                        log(obj("event", "repin", "dialog", chat.getDialogId(), "message", n, "dy", Math.round(dy)));
                    }
                }
                if (++passes >= 4) {
                    list.getViewTreeObserver().removeOnPreDrawListener(this);
                    return true;
                }
                return draw;
            }
        });
    }

    private static void deliver(JSONObject params) {
        final int index = params != null ? params.optInt("message", -1) : -1;
        final TLRPC.TL_updates updates = PromoDemoBots.arrival(index);
        final ArrayList<Integer> ids = new ArrayList<>();
        long did = 0;
        for (TLRPC.Update u : updates.updates) {
            final TLRPC.Message m = ((org.telegram.tgnet.tl.TL_update.TL_updateNewMessage) u).message;
            did = m.peer_id.user_id;
            rememberSent(did, m.id);
            ids.add(m.id);
        }
        final MessagesStorage storage = MessagesStorage.getInstance(UserConfig.selectedAccount);
        Utilities.stageQueue.postRunnable(() -> {
            int pts = storage.getLastPtsValue();
            for (TLRPC.Update u : updates.updates) {
                ((org.telegram.tgnet.tl.TL_update.TL_updateNewMessage) u).pts = ++pts;
            }
            MessagesController.getInstance(UserConfig.selectedAccount).processUpdates(updates, false);
        });
        log(obj("event", "delivered", "message", index, "dialog", did, "ids", String.valueOf(ids)));
    }

    /**
     * business_bots: the loop's way back — a snapshot of the window covers it, a fresh copy of the screen below the top
     * one (params.page, default the bottom-most non-tab screen: the Chatbots screen) is pushed without animation, and
     * the snapshot fades out linearly over params.fade clip s (one step in), drifting params.drift dp to the right; the
     * old screens leave the stack once the fade is done. Park a header animation first (parkHeaderLottie) so the fresh
     * screen's header rests on that frame.
     */
    private static void returnToStart(JSONObject params) throws Exception {
        final float fade = params != null ? (float) params.optDouble("fade", 0.233) : 0.233f;
        final float drift = params != null ? (float) params.optDouble("drift", 0) : 0f;
        final String page = params != null ? params.optString("page", null) : null;
        final long at = SystemClock.uptimeMillis();
        final View cover = coverWindow();
        ui(() -> {
            final List<BaseFragment> stack = new ArrayList<>(LaunchActivity.instance.getActionBarLayout().getFragmentStack());
            final BaseFragment top = stack.isEmpty() ? null : stack.get(stack.size() - 1);
            BaseFragment fresh;
            final ArrayList<BaseFragment> leaving = new ArrayList<>();
            try {
                if (page != null && !page.isEmpty()) {
                    fresh = fragmentByName(page);
                } else {
                    BaseFragment first = null;
                    for (int i = 1; i < stack.size(); i++) { // [0] = the main tabs
                        first = stack.get(i);
                        break;
                    }
                    if (first == null) {
                        throw new PromoDemoTargets.NotFound("returnToStart: nothing above the main tabs");
                    }
                    fresh = fragmentByName(first.getClass().getName());
                }
            } catch (PromoDemoTargets.NotFound e) {
                throw e;
            } catch (Exception e) {
                throw new PromoDemoTargets.NotFound("returnToStart: " + e);
            }
            for (int i = 1; i < stack.size(); i++) {
                leaving.add(stack.get(i));
            }
            if (top != null) {
                top.presentFragment(fresh, false, true);
            }
            if (cover != null) {
                // V4: genuine native screen-pop horizontal slide + subtle parallax on the revealed start screen (zero cross-fade)
                final float width = Math.max(cover.getWidth(), AndroidUtilities.displaySize.x);
                final long durMs = Math.max(320L, (long) (fade * 1000f));
                final android.view.View under = fresh.getFragmentView();
                if (under != null) {
                    under.setTranslationX(-width * 0.24f);
                    under.animate().translationX(0f).setDuration(durMs)
                            .setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT_QUINT).start();
                }
                cover.setAlpha(1f);
                cover.setTranslationX(0f);
                cover.setElevation(AndroidUtilities.dp(12));
                cover.animate().translationX(width).setDuration(durMs)
                        .setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT_QUINT)
                        .withEndAction(() -> {
                            if (cover.getParent() instanceof android.view.ViewGroup) {
                                ((android.view.ViewGroup) cover.getParent()).removeView(cover);
                            }
                            if (under != null) {
                                under.setTranslationX(0f);
                            }
                            for (BaseFragment f : leaving) {
                                f.removeSelfFromStack();
                            }
                        }).start();
            } else {
                for (BaseFragment f : leaving) {
                    f.removeSelfFromStack();
                }
            }
            return null;
        });
        log(obj("event", "returned to start", "coverMs", SystemClock.uptimeMillis() - at, "cover", cover != null));
    }

    /**
     * quick_replies: the loop's reset as a list scroll — a snapshot of the message list lies over it, every message the
     * session added is deleted at once (no item animation), and over params.duration clip s (ease in-out) the snapshot
     * slides up out of the list while the restored list rises from params.distance dp below (default: the list's height)
     * into place, as if the start were the list's continuation. Header and composer stay.
     */
    private static void slideReset(JSONObject params) {
        final float duration = params != null ? (float) params.optDouble("duration", 0.667) : 0.667f;
        // stage 2 (DECISIONS 42): params.effectFade — a running reaction effect rides with the cover and fades over this
        // share of the eased slide (0 = rides at full opacity until it leaves the screen)
        final float effectFade = params != null ? (float) params.optDouble("effectFade", 0.35) : 0.35f;
        final int[] heldEffects = {0};
        final ChatActivity chat = ui(PromoDemoTargets::chat);
        if (chat == null) {
            throw new PromoDemoTargets.NotFound("slideReset: no chat is open");
        }
        final long did = chat.getDialogId();
        final ArrayList<Integer> ids;
        synchronized (sentIds) {
            final ArrayList<Integer> l = sentIds.remove(did);
            ids = l == null ? new ArrayList<>() : new ArrayList<>(l);
        }
        ui(() -> {
            final RecyclerView list = chat.getChatListView();
            final android.view.ViewGroup parent = (android.view.ViewGroup) list.getParent();
            final android.graphics.Bitmap shot = android.graphics.Bitmap.createBitmap(Math.max(1, list.getWidth()), Math.max(1, list.getHeight()), android.graphics.Bitmap.Config.ARGB_8888);
            list.draw(new android.graphics.Canvas(shot));
            final float distance = params != null && params.has("distance") ? AndroidUtilities.dp((float) params.optDouble("distance")) : list.getHeight();
            final float baseY = list.getTranslationY();
            final float[] slid = {0f};
            final android.widget.ImageView cover = new android.widget.ImageView(list.getContext());
            cover.setImageBitmap(shot);
            cover.setScaleType(android.widget.ImageView.ScaleType.FIT_XY);
            final android.widget.FrameLayout.LayoutParams lp = new android.widget.FrameLayout.LayoutParams(list.getWidth(), list.getHeight());
            // stage 2 (DECISIONS 40/42): the snapshot exactly where the list draws, placed from the cover's own laid-out
            // frame — ChatActivityFragmentView.onLayout puts an unknown TOP|LEFT child under the action bar (top 108 dp)
            // while chatListView sits at -blurredViewTopOffset (-24 dp); setY before layout plus an absolute
            // setTranslationY(-distance * f) left it 132 dp low on the slide's first frame (the "jump back": quick_replies
            // f558, voice_to_text f601, animated_emoji f570)
            final Runnable place = () -> {
                cover.setTranslationX(list.getX() - cover.getLeft());
                cover.setTranslationY(list.getTop() + baseY - cover.getTop() - distance * slid[0]);
            };
            cover.addOnLayoutChangeListener((v, left, top, right, bottom, oldLeft, oldTop, oldRight, oldBottom) -> {
                place.run(); // the frame is known only in layout, which comes before the first draw
                chat.promoDemoInvalidateGlass();
            });
            parent.addView(cover, parent.indexOfChild(list) + 1, lp);
            // stage 2 (DECISIONS 42, voice_to_text f601): the reaction effect (ReactionsEffectOverlay, decor view) re-anchors
            // on every draw to its message's cell, which is in the live list translated below here and then deleted: it fell
            // off screen on the slide's first frame. Held at its last anchor, it rides with the cover and fades.
            final org.telegram.ui.Components.Reactions.ReactionsEffectOverlay[] effects = {
                    org.telegram.ui.Components.Reactions.ReactionsEffectOverlay.currentOverlay,
                    org.telegram.ui.Components.Reactions.ReactionsEffectOverlay.currentShortOverlay};
            for (org.telegram.ui.Components.Reactions.ReactionsEffectOverlay e : effects) {
                if (e != null) {
                    e.promoDemoHold = true;
                    heldEffects[0]++;
                }
            }
            final Runnable ride = () -> {
                final float alpha = effectFade > 0 ? Math.max(0f, 1f - slid[0] / effectFade) : 1f;
                for (org.telegram.ui.Components.Reactions.ReactionsEffectOverlay e : effects) {
                    if (e != null && e.windowView != null) {
                        e.windowView.setTranslationY(-distance * slid[0]);
                        e.windowView.setTransitionAlpha(alpha); // the overlay resets its own alpha on every draw
                    }
                }
            };
            final RecyclerView.ItemAnimator animator = list.getItemAnimator();
            list.setItemAnimator(null);
            list.setVerticalScrollBarEnabled(false); // the deletions would flash the scrollbar (not at the clip's start)
            if (!ids.isEmpty()) {
                MessagesController.getInstance(UserConfig.selectedAccount).deleteMessages(ids, null, null, did, 0, false, 0, true);
            }
            list.setTranslationY(baseY + distance);
            final android.animation.ValueAnimator a = android.animation.ValueAnimator.ofFloat(0f, 1f);
            a.setDuration((long) (duration * 1000));
            a.setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH);
            a.addUpdateListener(v -> {
                slid[0] = (float) v.getAnimatedValue();
                place.run();
                ride.run();
                list.setTranslationY(baseY + distance * (1f - slid[0]));
                chat.promoDemoInvalidateGlass();
            });
            a.addListener(new android.animation.AnimatorListenerAdapter() {
                @Override
                public void onAnimationEnd(android.animation.Animator animation) {
                    list.setTranslationY(baseY);
                    parent.removeView(cover);
                    if (heldEffects[0] > 0) {
                        org.telegram.ui.Components.Reactions.ReactionsEffectOverlay.removeCurrent(true); // off screen and faded by now
                    }
                    list.setItemAnimator(animator);
                    chat.promoDemoInvalidateGlass();
                }
            });
            a.start();
            return null;
        });
        log(obj("event", "slide reset", "dialog", did, "ids", String.valueOf(ids)));
    }

    /** {@code **bold**} markers removed, each span a TL_messageEntityBold (UTF-16 offsets, as the server counts). */
    static String parseBold(String src, ArrayList<TLRPC.MessageEntity> out) {
        final StringBuilder sb = new StringBuilder();
        int i = 0, start = -1;
        while (i < src.length()) {
            if (src.startsWith("**", i)) {
                if (start < 0) {
                    start = sb.length();
                } else {
                    final TLRPC.TL_messageEntityBold b = new TLRPC.TL_messageEntityBold();
                    b.offset = start;
                    b.length = sb.length() - start;
                    if (b.length > 0) {
                        out.add(b);
                    }
                    start = -1;
                }
                i += 2;
            } else {
                sb.append(src.charAt(i));
                i++;
            }
        }
        return sb.toString();
    }

    /** Ids a responder delivered into a chat (quick_replies' sends): deleted by the warm-up reset and clearChat. */
    static void rememberSentIds(long dialogId, java.util.List<Integer> ids) {
        for (int id : ids) {
            rememberSent(dialogId, id);
        }
    }

    private static void rememberSent(long dialogId, int id) {
        synchronized (sentIds) {
            ArrayList<Integer> ids = sentIds.get(dialogId);
            if (ids == null) {
                sentIds.put(dialogId, ids = new ArrayList<>());
            }
            ids.add(id);
        }
    }

    /**
     * Every message the script sent (and confirmed) or injected in the open chat deleted locally, no request: the app's
     * own removal (the item animator's fade, the empty view's fade-and-scale back in) returns the chat to its empty state.
     */
    private static void clearChat(JSONObject params) {
        final boolean rotateBack = params != null && params.optBoolean("rotateBack", false);
        final boolean fast = params == null || params.optBoolean("fast", true);
        final ChatActivity chat = ui(PromoDemoTargets::chat);
        if (chat == null) {
            throw new PromoDemoTargets.NotFound("clearChat: no chat is open (" + ui(PromoDemoTargets::screen) + ")");
        }
        confirmAll();
        final long did = chat.getDialogId();
        final ArrayList<Integer> ids;
        synchronized (sentIds) {
            final ArrayList<Integer> l = sentIds.remove(did);
            ids = l == null ? new ArrayList<>() : new ArrayList<>(l);
        }
        ui(() -> {
            if (!ids.isEmpty()) {
                MessagesController.getInstance(UserConfig.selectedAccount).deleteMessages(ids, null, null, did, 0, false, 0, true);
            }
            return null;
        });
        // demo: params.rotateBack — the wallpaper gradient steps back to where it was before the send (the loop's phase)
        final boolean rotated = rotateBack && Boolean.TRUE.equals(ui(() -> chat.promoDemoRotateBackgroundBack(fast)));
        log(obj("event", "chat cleared", "dialog", did, "ids", String.valueOf(ids), "rotatedBack", rotated));
    }

    /** The running sticker drivers by what they drive ("card", "sticker", "emoji"): ai_compose drives two at once. */
    private static final java.util.HashMap<String, Choreographer60FpsContent.FrameCallback> greetingDrivers = new java.util.HashMap<>();
    /** faster_download: the frame the allStickers driver last set on each sticker drawable. */
    private static final java.util.WeakHashMap<RLottieDrawable, Integer> allStickersLast = new java.util.WeakHashMap<>();
    /** The frame the driver set on its last tick (-1 = not driving); logged by logGeometry as the loop check. */
    static volatile int drivenFrame = -1;

    /**
     * The greeting card's sticker driven from the beat's time: on the first 60 fps content tick at or after it and on
     * every tick after ({@link Choreographer60FpsContent}, the Lottie clock, scaled with the take), the frame for that
     * tick — {@code params.frame} (default 0) plus the ticks elapsed, by time — is decoded synchronously
     * ({@code RLottieDrawable.setCurrentFrame(frame, false, true)}), so the tick's own draw shows it. Left to itself the
     * drawable decodes asynchronously and swaps either at the next vsync or at the next tick, which put the sticker one
     * frame apart at the two ends of the loop on one take in two; driven, two restarts an exact number of clip frames
     * apart leave the sticker in the same phase at both ends. The driver runs until the next playGreetingSticker or the
     * stage's end. Returns the uptime of the restart tick; the card must be in the chat (shown or not).
     */
    private static long playGreetingSticker(JSONObject params, long due) {
        final int frame = params != null ? params.optInt("frame", 0) : 0;
        // ai_compose: params.rate — sticker frames per clip frame (1296 / 1169: the frog plays exactly 9 loops between f0
        // and f1169 instead of being re-seeked on screen; a faster rate never repeats a frame)
        final double rate = params != null ? params.optDouble("rate", 1.0) : 1.0;
        final float ts = PromoDemo.timeScale();
        final double tickMs = 1000.0 / 60 * ts;
        final ChatActivity chat = ui(PromoDemoTargets::chat);
        // todo: params.message "sticker" = the chat's newest animated sticker message instead of the greeting card (its
        // cell looked up on every tick: off screen it is skipped, back on screen it shows the driven frame)
        // ai_compose: params.message "emoji" = the chat's newest message that is one big custom emoji (its drawable in the
        // cell's animated emoji stack), driven alongside a sticker
        final String messageKind = params != null ? params.optString("message", null) : null;
        final boolean messageEmoji = "emoji".equals(messageKind);
        // faster_download: params.message "allStickers" — every real sticker message of the chat on the same frame (two
        // copies of one sticker stay in phase across the loop)
        final boolean allStickers = "allStickers".equals(messageKind);
        final boolean messageSticker = "sticker".equals(messageKind) || messageEmoji || allStickers;
        // infinite_reactions (stage 3): params.stickerEmoji picks the sticker message by its emoji (🚀), not the newest
        // sticker (there the 🍎 — a still sticker — took the driver and the rocket ran free: a phase jump at the seam)
        final String stickerEmoji = params != null ? params.optString("stickerEmoji", null) : null;
        final int stickerMessageId = messageSticker && chat != null ? ui(() -> {
            for (org.telegram.messenger.MessageObject m : chat.messages) {
                if (m == null) {
                    continue;
                }
                // a lone (custom) emoji is an animated sticker too (MessageObject.emojiAnimatedSticker*): "sticker" means a
                // real sticker message, "emoji" the big emoji — both drawn by the cell's photo image
                final boolean bigEmoji = m.emojiAnimatedStickerId != null || m.emojiAnimatedSticker != null;
                if (stickerEmoji != null && !stickerEmoji.equals(m.getStickerEmoji())) {
                    continue;
                }
                if (m.isAnimatedSticker() && (messageEmoji == bigEmoji)) {
                    return m.getId();
                }
            }
            return 0;
        }) : 0;
        final String driverKey = messageEmoji ? "emoji" : messageSticker ? "sticker" : "card";
        final ChatGreetingsView card = chat != null && !messageSticker ? chat.promoDemoGreetingView() : null;
        if (card == null && stickerMessageId == 0 && !allStickers) {
            throw new PromoDemoTargets.NotFound("playGreetingSticker: no greeting card / sticker message in the chat (" + ui(PromoDemoTargets::screen) + ")");
        }
        final CountDownLatch fired = new CountDownLatch(1);
        final long[] at = {0};
        final int[] was = {-1};
        final boolean[] shown = {false};
        ui(() -> {
            final Choreographer60FpsContent c = Choreographer60FpsContent.getInstance();
            final Choreographer60FpsContent.FrameCallback previous = greetingDrivers.remove(driverKey);
            if (previous != null) {
                c.removeFrameCallback(previous);
            }
            final long[] tick0 = {-1};
            final int[] lastDriven = {-1};
            final RLottieDrawable[] lastDrawable = {null};
            final Choreographer60FpsContent.FrameCallback[] cb = new Choreographer60FpsContent.FrameCallback[1];
            cb[0] = frameTimeNanos -> {
                final long nowMs = frameTimeNanos / 1_000_000L;
                if (nowMs < due) {
                    return;
                }
                final java.util.List<RLottieDrawable> all = allStickers ? allStickersOf(chat) : null;
                final RLottieDrawable d = card != null ? card.stickerToSendView.getImageReceiver().getLottieAnimation()
                        : allStickers ? (all.isEmpty() ? null : all.get(0)) : stickerOf(chat, stickerMessageId);
                if (tick0[0] < 0) {
                    tick0[0] = nowMs;
                    shown[0] = card != null ? card.isShown() : d != null;
                    was[0] = d != null ? d.getCurrentFrame() : -1;
                    at[0] = SystemClock.uptimeMillis();
                    fired.countDown();
                }
                if (d == null || d.getFramesCount() <= 0) {
                    return;
                }
                if (messageEmoji) {
                    // quick_replies (stage 2): an AnimatedEmojies big emoji is a play-once drawable (ImageLoader "_nr_" ->
                    // autoRepeat 2, the cell sets 3 once it has played): it stops after its last frame (2) or after every
                    // frame (3), and the tick that restarts it cannot swap (its 60 fps callback, re-added during this tick,
                    // runs from the next one) — a held frame per stop. Looping, it never stops (custom emoji already loop).
                    // Every tick: a re-bound cell sets 3 again between ticks.
                    d.setAutoRepeat(1);
                }
                final int k;
                if (messageSticker) {
                    // todo: the frame steps half a clip frame after each captured frame's slot (t0 + n slots), so a late
                    // tick still lands before the next slot; a frame is decoded only when it changes (a forced decode of
                    // the same frame on every 60 Hz tick kept the main thread busy: stalls in the take)
                    final long nDue = Math.round((due - t0) / tickMs);
                    k = (int) (Math.floor((nowMs - t0) / tickMs + 0.5) - nDue);
                } else {
                    k = (int) Math.round((nowMs - tick0[0]) / tickMs);
                }
                final int step = rate == 1.0 ? k : (int) Math.round(k * rate);
                final int f = ((frame + step) % d.getFramesCount() + d.getFramesCount()) % d.getFramesCount();
                if (allStickers) {
                    // each copy decoded when the frame the driver set on it changes (its own counter can run ahead of
                    // the picture it shows)
                    for (RLottieDrawable each : all) {
                        final Integer last = allStickersLast.get(each);
                        if (last == null || last != f) {
                            each.setCurrentFrame(f, false, true);
                            allStickersLast.put(each, f);
                        }
                    }
                    lastDriven[0] = f;
                    drivenFrame = f;
                    return;
                }
                if (messageSticker && f == lastDriven[0] && d == lastDrawable[0]) {
                    return;
                }
                lastDriven[0] = f;
                lastDrawable[0] = d;
                d.setCurrentFrame(f, false, true);
                drivenFrame = f;
            };
            greetingDrivers.put(driverKey, cb[0]);
            drivenFrame = -1;
            c.addFrameCallback(cb[0], 60);
            return null;
        });
        try {
            fired.await(Math.max(1000, due - SystemClock.uptimeMillis() + 3000), TimeUnit.MILLISECONDS);
        } catch (InterruptedException ignore) {
        }
        if (at[0] == 0) {
            throw new PromoDemoTargets.NotFound("playGreetingSticker: the 60 fps content tick never came");
        }
        log(obj("event", "greeting sticker restart", "frame", frame, "wasFrame", was[0], "cardShown", shown[0], "lateMs", at[0] - due, "driven", true));
        return at[0];
    }

    /** faster_download: the Lottie drawables of every laid-out real sticker message (not a big emoji). */
    private static java.util.List<RLottieDrawable> allStickersOf(ChatActivity chat) {
        final java.util.ArrayList<RLottieDrawable> out = new java.util.ArrayList<>();
        final org.telegram.ui.Components.RecyclerListView list = chat != null ? chat.getChatListView() : null;
        for (int i = 0; list != null && i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof org.telegram.ui.Cells.ChatMessageCell) {
                final org.telegram.messenger.MessageObject m = ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject();
                final boolean bigEmoji = m != null && (m.emojiAnimatedStickerId != null || m.emojiAnimatedSticker != null);
                final RLottieDrawable d = m != null && m.isAnimatedSticker() && !bigEmoji ? ((org.telegram.ui.Cells.ChatMessageCell) child).getPhotoImage().getLottieAnimation() : null;
                if (d != null && d.getFramesCount() > 0 && !out.contains(d)) {
                    out.add(d);
                }
            }
        }
        return out;
    }

    /** The Lottie drawable of the visible cell of message {@code id} (a sticker), or null while it is off screen. */
    private static RLottieDrawable stickerOf(ChatActivity chat, int id) {
        final org.telegram.ui.Components.RecyclerListView list = chat != null ? chat.getChatListView() : null;
        for (int i = 0; list != null && i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof org.telegram.ui.Cells.ChatMessageCell) {
                final org.telegram.ui.Cells.ChatMessageCell cell = (org.telegram.ui.Cells.ChatMessageCell) child;
                if (cell.getMessageObject() != null && cell.getMessageObject().getId() == id) {
                    return cell.getPhotoImage().getLottieAnimation();
                }
            }
        }
        return null;
    }

    /** The sticker driver of playGreetingSticker removed (the stage's end). */
    private static void stopGreetingDriver() {
        ui(() -> {
            for (Choreographer60FpsContent.FrameCallback driver : greetingDrivers.values()) {
                Choreographer60FpsContent.getInstance().removeFrameCallback(driver);
            }
            greetingDrivers.clear();
            drivenFrame = -1;
            return null;
        });
    }

    private static final class Pending {
        final TLObject req;
        final RequestDelegate onComplete;
        final RequestDelegateTimestamp onCompleteTimestamp;
        final long dialogId;

        Pending(TLObject req, RequestDelegate onComplete, RequestDelegateTimestamp onCompleteTimestamp, long dialogId) {
            this.req = req;
            this.onComplete = onComplete;
            this.onCompleteTimestamp = onCompleteTimestamp;
            this.dialogId = dialogId;
        }
    }

    private static final ArrayList<Pending> pending = new ArrayList<>();
    private static final HashMap<Long, ArrayList<Integer>> sentIds = new HashMap<>();

    /**
     * Called from {@link PromoDemo#handleRequest}: a sent text message is held (its bubble shows the clock) until the
     * confirmSentMessages command, or autoConfirm seconds of the clip, answer it like the server would.
     */
    static boolean holdRequest(TLObject req, RequestDelegate onComplete, RequestDelegateTimestamp onCompleteTimestamp) {
        final PromoDemoScript s = current;
        if (s == null || !(req instanceof TLRPC.TL_messages_sendMessage || req instanceof TLRPC.TL_messages_sendMedia)) {
            return false;
        }
        // todo: a checklist is sent as messages.sendMedia (held and confirmed the same way)
        final long did = DialogObject.getPeerDialogId(req instanceof TLRPC.TL_messages_sendMessage
                ? ((TLRPC.TL_messages_sendMessage) req).peer : ((TLRPC.TL_messages_sendMedia) req).peer);
        synchronized (pending) {
            pending.add(new Pending(req, onComplete, onCompleteTimestamp, did));
        }
        log(obj("event", "send held", "dialog", did, "autoConfirm", s.autoConfirm));
        if (s.autoConfirm >= 0) {
            Utilities.stageQueue.postRunnable(PromoDemoScript::confirmAll, PromoDemo.scaledDuration((long) (s.autoConfirm * 1000)));
        }
        return true;
    }

    /** Answers every held send with the server's confirmation (the clock becomes a check). */
    static void confirmAll() {
        final ArrayList<Pending> list;
        synchronized (pending) {
            list = new ArrayList<>(pending);
            pending.clear();
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        for (Pending p : list) {
            final TLRPC.TL_updateShortSentMessage res = new TLRPC.TL_updateShortSentMessage();
            res.out = true;
            res.flags |= 2;
            res.id = seeder != null ? seeder.allocateMessageId() : (int) (System.currentTimeMillis() / 1000);
            res.date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime();
            res.pts = MessagesStorage.getInstance(UserConfig.selectedAccount).getLastPtsValue() + 1;
            res.pts_count = 1;
            synchronized (sentIds) {
                ArrayList<Integer> ids = sentIds.get(p.dialogId);
                if (ids == null) {
                    sentIds.put(p.dialogId, ids = new ArrayList<>());
                }
                ids.add(res.id);
            }
            log(obj("event", "send confirmed", "dialog", p.dialogId, "id", res.id));
            Utilities.stageQueue.postRunnable(() -> {
                if (p.onComplete != null) {
                    p.onComplete.run(res, null);
                } else if (p.onCompleteTimestamp != null) {
                    p.onCompleteTimestamp.run(res, null, SystemClock.elapsedRealtime());
                }
            });
            final PromoDemoScript script = current;
            if (script != null && script.confirmRead) {
                // the chat reads it at once (the seeded outbox read state ends at the newest seeded message): ✓✓
                final long did = p.dialogId;
                final int maxId = res.id;
                Utilities.stageQueue.postRunnable(() -> {
                    final MessagesController mc = MessagesController.getInstance(UserConfig.selectedAccount);
                    final ArrayList<TLRPC.Update> ups = new ArrayList<>();
                    final TLRPC.Chat chat = did < 0 ? mc.getChat(-did) : null;
                    if (chat != null && org.telegram.messenger.ChatObject.isChannel(chat)) {
                        final org.telegram.tgnet.tl.TL_update.TL_updateReadChannelOutbox u = new org.telegram.tgnet.tl.TL_update.TL_updateReadChannelOutbox();
                        u.channel_id = -did;
                        u.max_id = maxId;
                        ups.add(u);
                    } else {
                        final org.telegram.tgnet.tl.TL_update.TL_updateReadHistoryOutbox u = new org.telegram.tgnet.tl.TL_update.TL_updateReadHistoryOutbox();
                        if (did < 0) {
                            u.peer = new TLRPC.TL_peerChat();
                            u.peer.chat_id = -did;
                        } else {
                            u.peer = new TLRPC.TL_peerUser();
                            u.peer.user_id = did;
                        }
                        u.max_id = maxId;
                        ups.add(u);
                    }
                    mc.processUpdateArray(ups, null, null, false, 0);
                    log(obj("event", "send read", "dialog", did, "maxId", maxId));
                }, PromoDemo.scaledDuration(30));
            }
        }
    }

    /** The screen's geometry (on the UI thread): the fragment, its lists' scroll state and first rows, the newest message cell. */
    static void logGeometry(String tag) {
        final BaseFragment f = PromoDemoTargets.fragment();
        final JSONObject o = obj("event", "geometry", "tag", tag, "screen", f == null ? "none" : f.getClass().getSimpleName());
        try {
            final JSONArray lists = new JSONArray();
            final View view = f != null ? f.getFragmentView() : null;
            final List<View> found = new ArrayList<>();
            if (view != null) {
                PromoDemoTargets.collect(view, found, v -> v instanceof RecyclerView);
            }
            for (int i = 0; i < found.size() && i < 4; i++) {
                final RecyclerView r = (RecyclerView) found.get(i);
                final int[] loc = new int[2];
                r.getLocationInWindow(loc);
                final JSONObject l = obj("class", r.getClass().getSimpleName(), "y", loc[1], "children", r.getChildCount(),
                        "offset", r.computeVerticalScrollOffset());
                if (r.getChildCount() > 0) {
                    final View first = r.getChildAt(0);
                    final int[] fl = new int[2];
                    first.getLocationInWindow(fl);
                    l.put("first", first.getClass().getSimpleName() + "@" + fl[1]);
                    final View last = r.getChildAt(r.getChildCount() - 1);
                    last.getLocationInWindow(fl);
                    l.put("last", last.getClass().getSimpleName() + "@" + fl[1] + "+" + last.getHeight());
                    if (r.getChildCount() <= 24) { // every laid-out row: adapter position, window top and height (px and dp)
                        final JSONArray rows = new JSONArray();
                        for (int c = 0; c < r.getChildCount(); c++) {
                            final View child = r.getChildAt(c);
                            child.getLocationInWindow(fl);
                            rows.put(obj("pos", r.getChildAdapterPosition(child), "class", child.getClass().getSimpleName(),
                                    "top", fl[1], "height", child.getHeight(), "topDp", dp(fl[1]), "heightDp", dp(child.getHeight())));
                        }
                        l.put("rows", rows);
                    }
                }
                lists.put(l);
            }
            o.put("lists", lists);
            final JSONObject folderTags = PromoDemoFolderTags.geometry(); // the folder tabs' labels and the rows' tag pills
            if (folderTags != null) {
                o.put("folderTags", folderTags);
            }
            if (f instanceof ProfileActivity) { // the business profile's rows and the hours arrow (the business_hours clip)
                final ProfileActivity p = (ProfileActivity) f;
                final JSONObject profile = obj("bioRow", p.promoDemoRow("bio"), "hoursRow", p.promoDemoRow("hours"), "locationRow", p.promoDemoRow("location"),
                        "sharedMediaRow", p.promoDemoRow("sharedMedia"), "hoursExpanded", p.promoDemoHoursExpanded(), "extraHeight", p.promoDemoExtraHeight());
                try {
                    final PromoDemoAutopilot.Point arrow = PromoDemoTargets.resolveOnUi("profile.row:BusinessHours.chevron");
                    profile.put("arrow", new JSONArray().put(screenDpX(arrow)).put(screenDpY(arrow)));
                } catch (PromoDemoTargets.NotFound ignore) {
                }
                try { // the location row's map thumbnail (the business_location clip)
                    final PromoDemoAutopilot.Point thumb = PromoDemoTargets.resolveOnUi("profile.row:Location.thumbnail");
                    profile.put("thumb", new JSONArray().put(screenDpX(thumb)).put(screenDpY(thumb)));
                } catch (PromoDemoTargets.NotFound ignore) {
                }
                o.put("profile", profile);
            }
            if (f instanceof ChatActivity) {
                final ChatActivity chat = (ChatActivity) f;
                final ChatGreetingsView card = chat.promoDemoGreetingView();
                if (card != null && card.isShown()) { // the empty chat's greeting card and the phase of its sticker (loop check)
                    final int[] loc = new int[2];
                    card.getLocationInWindow(loc);
                    final JSONObject g = obj("top", loc[1], "height", card.getHeight(), "topDp", dp(loc[1]), "heightDp", dp(card.getHeight()),
                            "left", loc[0], "width", card.getWidth());
                    card.stickerToSendView.getLocationInWindow(loc);
                    g.put("sticker", obj("top", loc[1], "topDp", dp(loc[1]), "size", card.stickerToSendView.getWidth()));
                    final RLottieDrawable d = card.stickerToSendView.getImageReceiver().getLottieAnimation();
                    if (d != null) {
                        g.put("stickerFrame", d.getCurrentFrame());
                        g.put("stickerFrames", d.getFramesCount());
                        g.put("stickerRunning", d.isRunning());
                        g.put("drivenFrame", drivenFrame);
                    }
                    o.put("greeting", g);
                } else if (drivenFrame >= 0) { // todo: a driven message sticker's frame (loop check)
                    o.put("drivenFrame", drivenFrame);
                }
                try {
                    final org.telegram.messenger.MessageObject m = PromoDemoTargets.message(chat, 0, null, "geometry");
                    final org.telegram.ui.Cells.ChatMessageCell cell = PromoDemoTargets.cellOf(chat, m);
                    if (cell != null) {
                        final int[] loc = new int[2];
                        cell.getLocationInWindow(loc);
                        o.put("newest", m.getId() + "@" + loc[0] + "," + loc[1] + " " + cell.getWidth() + "x" + cell.getHeight());
                    }
                } catch (PromoDemoTargets.NotFound ignore) {
                }
            }
        } catch (Throwable e) {
            put(o, "error", String.valueOf(e));
        }
        log(o);
    }

    // ---------------------------------------------------------------- the flash (time anchor)

    /**
     * A black full-screen view for {@value #FLASH_MS} ms real, drawn on top of the activity: the recording's time
     * anchor. Returns the uptime of its first draw ("positioned"); it lies inside the lead, which the finisher cuts.
     */
    private static long flash() {
        final CountDownLatch drawn = new CountDownLatch(1);
        final long[] at = {0};
        AndroidUtilities.runOnUIThread(() -> {
            try {
                final ViewGroup decor = (ViewGroup) LaunchActivity.instance.getWindow().getDecorView();
                final View v = new View(decor.getContext()) {
                    @Override
                    protected void onDraw(android.graphics.Canvas canvas) {
                        super.onDraw(canvas);
                        if (at[0] == 0) {
                            at[0] = SystemClock.uptimeMillis();
                            drawn.countDown();
                        }
                    }
                };
                v.setWillNotDraw(false);
                v.setBackgroundColor(0xff000000);
                v.setElevation(AndroidUtilities.dp(1000));
                decor.addView(v, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
                v.postDelayed(() -> decor.removeView(v), FLASH_MS);
            } catch (Throwable e) {
                Log.e(TAG, "flash", e);
                at[0] = SystemClock.uptimeMillis();
                drawn.countDown();
            }
        });
        try {
            drawn.await(3, TimeUnit.SECONDS);
        } catch (InterruptedException ignore) {
        }
        return at[0] != 0 ? at[0] : SystemClock.uptimeMillis();
    }

    // ---------------------------------------------------------------- helpers

    interface Check {
        boolean ok();
    }

    private static void waitFor(String what, Check check) throws Exception {
        final long until = SystemClock.uptimeMillis() + 15000;
        while (SystemClock.uptimeMillis() < until) {
            final boolean ok = Boolean.TRUE.equals(ui(check::ok));
            if (ok) {
                return;
            }
            SystemClock.sleep(50);
        }
        throw new PromoDemoTargets.NotFound("timed out waiting for " + what + " (" + ui(PromoDemoTargets::screen) + ")");
    }

    /** A pause for the UI to settle: real seconds plus the same in clip time (animations run timeScale slower). */
    private static void settle(double seconds) {
        SystemClock.sleep((long) (seconds * 1000 * (1 + PromoDemo.timeScale())));
    }

    static <T> T ui(Callable<T> call) {
        final CountDownLatch done = new CountDownLatch(1);
        final Object[] out = new Object[2];
        AndroidUtilities.runOnUIThread(() -> {
            try {
                out[0] = call.call();
            } catch (Throwable e) {
                out[1] = e;
            } finally {
                done.countDown();
            }
        });
        try {
            done.await(5, TimeUnit.SECONDS);
        } catch (InterruptedException ignore) {
        }
        if (out[1] instanceof RuntimeException) {
            throw (RuntimeException) out[1];
        }
        if (out[1] != null) {
            throw new RuntimeException((Throwable) out[1]);
        }
        //noinspection unchecked
        return (T) out[0];
    }

    static void sleepUntil(long uptime) {
        long d;
        while ((d = uptime - SystemClock.uptimeMillis()) > 0) {
            SystemClock.sleep(Math.min(d, 4));
        }
    }

    private static double clip(long uptime, float ts) {
        return Math.round((uptime - t0) / ts) / 1000.0;
    }

    private static double dp(float px) {
        return Math.round(px / AndroidUtilities.density * 10) / 10.0;
    }

    /** A window point as screen dp: the window's own position on screen added (a popup window is not at 0,0). */
    private static double screenDpX(PromoDemoAutopilot.Point p) {
        return dp(p.x + windowOffset(p.root)[0]);
    }

    private static double screenDpY(PromoDemoAutopilot.Point p) {
        return dp(p.y + windowOffset(p.root)[1]);
    }

    private static int[] windowOffset(View root) {
        final int[] loc = new int[2];
        if (root != null) {
            try {
                root.getLocationOnScreen(loc);
            } catch (Throwable ignore) {
            }
        }
        return loc;
    }

    private static void addTap(JSONObject tap) {
        synchronized (taps) {
            taps.add(tap);
        }
    }

    private static JSONObject beatLog(Beat b, boolean record, Object... kv) {
        final JSONObject o = obj("beat", b.index, "action", b.action, "target", b.target, "scheduled", b.t);
        if (!record) {
            put(o, "warmup", true);
        }
        if (b.hidden) {
            put(o, "hidden", true);
        }
        for (int i = 0; i + 1 < kv.length; i += 2) {
            if (kv[i + 1] != null) {
                put(o, String.valueOf(kv[i]), kv[i + 1]);
            }
        }
        if (b.note != null) {
            put(o, "note", b.note);
        }
        return o;
    }

    static void put(JSONObject o, String key, Object value) {
        try {
            o.put(key, value);
        } catch (Exception ignore) {
        }
    }

    static JSONObject obj(Object... kv) {
        final JSONObject o = new JSONObject();
        try {
            for (int i = 0; i + 1 < kv.length; i += 2) {
                if (kv[i + 1] != null) {
                    o.put(String.valueOf(kv[i]), kv[i + 1]);
                }
            }
        } catch (Exception ignore) {
        }
        return o;
    }

    static File outDir() {
        final File d = new File(new File(PromoDemo.baseFilesDir(), "promo-demo"), "out");
        //noinspection ResultOfMethodCallIgnored
        d.mkdirs();
        return d;
    }

    private static synchronized void openLog(boolean truncate) {
        try {
            if (logWriter != null) {
                logWriter.close();
                logWriter = null;
            }
            final File f = new File(outDir(), "autopilot.log");
            if (truncate && f.exists()) {
                //noinspection ResultOfMethodCallIgnored
                f.delete();
            }
            logWriter = new FileWriter(f, true);
        } catch (Throwable e) {
            Log.e(TAG, "script log", e);
        }
    }

    static synchronized void log(JSONObject o) {
        final String line = o.toString();
        Log.i(TAG, "script " + line);
        try {
            if (logWriter == null) {
                openLog(false);
            }
            if (logWriter != null) {
                logWriter.write(line);
                logWriter.write('\n');
                logWriter.flush();
            }
        } catch (Throwable e) {
            Log.e(TAG, "script log", e);
        }
    }

    private void writeTaps() {
        try {
            final JSONObject o = new JSONObject();
            o.put("screen_width_pt", Math.round(AndroidUtilities.displaySize.x / AndroidUtilities.density));
            o.put("screen_height_pt", Math.round(screenHeightPx() / AndroidUtilities.density));
            o.put("density", AndroidUtilities.density);
            o.put("timeScale", PromoDemo.timeScale());
            o.put("feature", feature);
            final JSONArray arr = new JSONArray();
            synchronized (taps) {
                for (JSONObject t : taps) {
                    arr.put(t);
                }
            }
            o.put("taps", arr);
            final File f = new File(outDir(), "taps.json");
            try (FileWriter w = new FileWriter(f, false)) {
                w.write(o.toString(2));
            }
            log(obj("event", "taps written", "count", arr.length(), "file", f.getAbsolutePath()));
        } catch (Throwable e) {
            Log.e(TAG, "taps.json", e);
            log(obj("event", "error", "error", "taps.json: " + e));
        }
    }
}

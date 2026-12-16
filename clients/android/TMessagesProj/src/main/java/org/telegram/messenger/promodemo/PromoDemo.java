package org.telegram.messenger.promodemo;

import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.text.TextUtils;
import android.util.Log;

import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.FileLog;
import org.telegram.tgnet.RequestDelegate;
import org.telegram.tgnet.RequestDelegateTimestamp;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_stories;

import java.io.File;

/**
 * Offline promo-demo mode (Android counterpart of the iOS {@code --wallet-demo} launch flag).
 *
 * Enabled by the system property {@value #PROP_ENABLED} (set with {@code adb shell setprop}) before the
 * process starts; the launch intent extras {@value #EXTRA_DEMO}, {@value #EXTRA_NETWORK} and
 * {@value #EXTRA_SCENARIO} refine it. When enabled:
 *   - all app state goes to an isolated {@link PromoDemoContext} (wiped on every launch),
 *   - the network layer is stubbed (requests are accepted and never answered, state = connected),
 *   - a fabricated account, chat list and stories are seeded from the JSON profile,
 *   - every one-time hint/tooltip is pre-dismissed and the profile's theme is applied.
 * Nothing in here is reachable unless the property/extra is present.
 */
public final class PromoDemo {

    public static final String TAG = "PromoDemo";
    public static final String PROP_ENABLED = "debug.tg.promo_demo";
    public static final String PROP_NETWORK = "debug.tg.promo_demo_network";
    public static final String PROP_SCENARIO = "debug.tg.promo_demo_scenario";
    public static final String EXTRA_DEMO = "demo";
    public static final String EXTRA_NETWORK = "demoNetwork";
    public static final String EXTRA_SCENARIO = "demoScenario";
    public static final String EXTRA_PROFILE = "demoProfile";
    public static final String EXTRA_TIME_SCALE = "demoTimeScale";
    public static final String PROP_TIME_SCALE = "debug.tg.promo_demo_timescale";
    public static final String ACTION_COMMAND = "org.telegram.messenger.PROMO_DEMO";

    public static final String NETWORK_FAST = "fast";
    public static final String NETWORK_SLOW = "slow";

    private static volatile boolean enabled;
    private static String demoName;
    private static String networkMode;
    private static String scenario;
    private static File profileFile;
    private static PromoDemoProfile profile;
    private static float timeScale = 1f;
    private static PromoDemoSeeder seeder;
    private static Context baseContext;

    private PromoDemo() {}

    public static boolean isEnabled() {
        return enabled;
    }

    public static boolean isSlowNetwork() {
        return enabled && NETWORK_SLOW.equals(networkMode);
    }

    public static String getScenario() {
        return scenario;
    }

    /** Fade-in of the story loading shimmer in slow mode (ms); the app's own value is 500. */
    public static int shimmerFadeInMs() {
        return profile != null ? profile.shimmerFadeInMs : 500;
    }

    /** Sweep speed of the story loading shimmer in slow mode; the app's own value is 1.3 (CellFlickerDrawable uses the scaled clock). */
    public static float shimmerSpeed() {
        return profile != null ? profile.shimmerSpeed : 1.3f;
    }

    /** Story-to-story transition length (ms, real time) when the profile sets one; 0 = app default. */
    public static int transitionDurationMs() {
        return profile != null ? profile.transitionDurationMs : 0;
    }

    /** Interpolator for the story-to-story transition (Material 3 emphasized by default). */
    public static android.view.animation.Interpolator transitionInterpolator() {
        String e = profile != null ? profile.transitionEasing : "emphasized";
        android.graphics.Path path = new android.graphics.Path();
        switch (e) {
            case "linear":
                return t -> t;
            case "standard":
                return new android.view.animation.PathInterpolator(0.2f, 0f, 0f, 1f);
            case "emphasizedDecelerate":
                return new android.view.animation.PathInterpolator(0.05f, 0.7f, 0.1f, 1f);
            case "emphasizedAccelerate":
                return new android.view.animation.PathInterpolator(0.3f, 0f, 0.8f, 0.15f);
            default: // M3 emphasized: M 0,0 C 0.05,0 0.133333,0.06 0.166666,0.4 C 0.208333,0.82 0.25,1 1,1
                path.moveTo(0f, 0f);
                path.cubicTo(0.05f, 0f, 0.133333f, 0.06f, 0.166666f, 0.4f);
                path.cubicTo(0.208333f, 0.82f, 0.25f, 1f, 1f, 1f);
                return new android.view.animation.PathInterpolator(path);
        }
    }

    /** Cycle length of the shimmer sweep in parent widths (app default 1.2); ~0.8 keeps the band on screen continuously. */
    public static float shimmerRepeat() {
        return profile != null ? profile.shimmerRepeat : 1.2f;
    }

    /**
     * Slow-motion factor for recording: the emulator cannot render+capture 1280x2856 at 60 fps, so every
     * motion runs N times slower (animator scale on the device, scripted gestures, video playback and the
     * app's own clock-based animations below) and the capture is sped up N times afterwards. 1 = real time.
     */
    public static float timeScale() {
        return enabled ? timeScale : 1f;
    }

    /** Playback speed of story videos: 1/timeScale, so that the sped-up recording plays them at natural speed. */
    public static float storyPlaybackSpeed() {
        return enabled ? 1f / timeScale : 1f;
    }

    /** Duration helper for clock-based animations (AnimatedFloat, timers). */
    public static long scaledDuration(long ms) {
        return enabled && timeScale != 1f ? (long) (ms * timeScale) : ms;
    }

    private static long anchorUptime, anchorElapsed, anchorWall, anchorNanos;

    private static void anchorClocks() {
        anchorNanos = System.nanoTime();
        anchorUptime = android.os.SystemClock.uptimeMillis();
        anchorElapsed = android.os.SystemClock.elapsedRealtime();
        anchorWall = System.currentTimeMillis();
    }

    /**
     * Demo time for animations that run on their own clock: real time slowed down by the time scale,
     * counted from the demo's start, so a slow-motion take sped up N times shows them at their natural speed.
     * For {@code SystemClock.uptimeMillis()} and {@code AnimationUtils.currentAnimationTimeMillis()} (same base).
     */
    public static long uptime(long real) {
        return enabled && timeScale != 1f ? anchorUptime + (long) ((real - anchorUptime) / timeScale) : real;
    }

    /** {@link #uptime} for {@code SystemClock.elapsedRealtime()}. */
    public static long elapsed(long real) {
        return enabled && timeScale != 1f ? anchorElapsed + (long) ((real - anchorElapsed) / timeScale) : real;
    }

    /** {@link #uptime} for {@code System.nanoTime()}. */
    public static long nanos(long real) {
        return enabled && timeScale != 1f ? anchorNanos + (long) ((real - anchorNanos) / timeScale) : real;
    }

    /** {@link #uptime} for {@code System.currentTimeMillis()}. */
    public static long wall(long real) {
        return enabled && timeScale != 1f ? anchorWall + (long) ((real - anchorWall) / timeScale) : real;
    }

    /** The main tab the app opens on ("settings" or "profile"), from the profile's "startTab"; null = the app's own (Chats). */
    public static String startTab() {
        return enabled && profile != null && profile.raw != null ? profile.raw.optString("startTab", null) : null;
    }

    public static PromoDemoProfile getProfile() {
        return profile;
    }

    /** The real app's files dir (not the wiped demo one): the script's autopilot.log and taps.json live there. */
    public static File baseFilesDir() {
        return baseContext != null ? baseContext.getFilesDir() : ApplicationLoader.applicationContext.getFilesDir();
    }

    /**
     * No quick-reactions bubble next to a message selected by a long press (profile "hideSelectionReactions", or the
     * quote clip's): offline there are no reactions, it would show only its expand button.
     */
    public static boolean hideSelectionReactions() {
        return enabled && (profile != null && profile.raw != null && profile.raw.optBoolean("hideSelectionReactions", false) || PromoDemoQuote.hideSelectionReactions());
    }

    /**
     * Chat screens' status-bar icons fixed by the profile ("statusBarIcons": "dark" | "light"): a chat picks them from its
     * wallpaper's top colour, so a switch between chats with different wallpapers flipped them mid-clip (business_intro,
     * DECISIONS 37). 0 = the app decides, 1 = dark icons, 2 = light icons.
     */
    public static int chatStatusBarIcons() {
        if (!enabled || profile == null || profile.raw == null) {
            return 0;
        }
        final String v = profile.raw.optString("statusBarIcons", "");
        return "dark".equals(v) ? 1 : "light".equals(v) ? 2 : 0;
    }

    public static PromoDemoSeeder getSeeder() {
        return seeder;
    }

    /** Must run first thing in {@code ApplicationLoader.onCreate}, before any SharedPreferences read. */
    public static void installIfRequested(ApplicationLoader app) {
        String value = systemProperty(PROP_ENABLED);
        if (TextUtils.isEmpty(value)) {
            return;
        }
        baseContext = app;
        demoName = value;
        networkMode = systemProperty(PROP_NETWORK);
        scenario = systemProperty(PROP_SCENARIO);
        profileFile = resolveProfile(app, value);
        if (profileFile == null || !profileFile.exists()) {
            Log.e(TAG, "profile not found for '" + value + "' (expected " + profileFile + "); demo mode NOT enabled");
            return;
        }
        PromoDemoContext ctx = new PromoDemoContext(app);
        ctx.wipe();
        ApplicationLoader.applicationContext = ctx;
        enabled = true;
        try {
            profile = PromoDemoProfile.load(profileFile);
        } catch (Exception e) {
            Log.e(TAG, "failed to parse profile " + profileFile, e);
            enabled = false;
            ApplicationLoader.applicationContext = app;
            return;
        }
        if (TextUtils.isEmpty(networkMode)) {
            networkMode = profile.networkMode;
        }
        timeScale = profile.timeScale;
        String ts = systemProperty(PROP_TIME_SCALE);
        if (!TextUtils.isEmpty(ts)) {
            try { timeScale = Float.parseFloat(ts); } catch (NumberFormatException ignore) {}
        }
        anchorClocks();
        PromoDemoQuote.prepare(profile);
        PromoDemoScript.prepare(profile);
        PromoDemoFolderTags.prepare(profile);
        PromoDemoBusinessHours.prepare(profile);
        PromoDemoAway.prepare(profile);
        PromoDemoSeeder.writeEarlyPreferences(ctx, profile);
        Log.i(TAG, "enabled: profile=" + profileFile + " network=" + networkMode + " scenario=" + scenario);
    }

    /** Called from {@code LaunchActivity.onCreate} before {@code postInitApplication}. */
    public static void onLaunchIntent(Intent intent) {
        if (intent == null) {
            return;
        }
        String demo = intent.getStringExtra(EXTRA_DEMO);
        if (!enabled) {
            if (!TextUtils.isEmpty(demo)) {
                Log.e(TAG, "intent asks for demo '" + demo + "' but the process was not started with the "
                        + PROP_ENABLED + " property; run `adb shell setprop " + PROP_ENABLED + " " + demo + "` and relaunch");
            }
            return;
        }
        String network = intent.getStringExtra(EXTRA_NETWORK);
        if (!TextUtils.isEmpty(network)) {
            networkMode = network;
        }
        String sc = intent.getStringExtra(EXTRA_SCENARIO);
        if (!TextUtils.isEmpty(sc)) {
            scenario = sc;
        }
        String ts = intent.getStringExtra(EXTRA_TIME_SCALE);
        if (!TextUtils.isEmpty(ts)) {
            try { timeScale = Float.parseFloat(ts); } catch (NumberFormatException ignore) {}
            anchorClocks();
        }
        Log.i(TAG, "launch intent: network=" + networkMode + " scenario=" + scenario + " timeScale=" + timeScale);
    }

    /** Called at the end of {@code ApplicationLoader.postInitApplication}. */
    public static void onPostInit() {
        if (!enabled || seeder != null) {
            return;
        }
        try {
            seeder = new PromoDemoSeeder(profile, isSlowNetwork());
            seeder.seed();
            PromoDemoAway.stage(); // the greeting sticker of an empty chat, where the loader looks for it
            org.telegram.ui.Stories.StoryViewer.currentSpeed = storyPlaybackSpeed(); // story videos play in the same slow motion (StoryViewer.setSpeed keeps it)
            PromoDemoActions.register(ApplicationLoader.applicationContext);
            PromoDemoTranslations.applyDialogs(); // translations: the seeded chats with "translateFrom" translatable, off
            Log.i(TAG, "seeded (network=" + networkMode + ")");
        } catch (Throwable e) {
            Log.e(TAG, "seeding failed", e);
            FileLog.e(e);
        }
    }

    /**
     * Replacement for ConnectionsManager.sendRequest: requests are accepted and silently never answered
     * (answering with an error would make several callers retry in a loop), except the few a demo answers itself
     * ({@link PromoDemoQuote#respond}: the sent message's confirmation; {@link PromoDemoFolderTags#respond}: the
     * profile's folders as messages.getDialogFilters' answer; {@link PromoDemoBusinessHours#respond}: a business
     * profile's pinned posts, shared-media counters and the timezone list; {@link PromoDemoAway#respond}: the greeting
     * sticker of an empty chat). Returns a request token.
     */
    public static int handleRequest(int account, TLObject object, RequestDelegate onComplete, RequestDelegateTimestamp onCompleteTimestamp, int token) {
        if (object == null) {
            return token;
        }
        if (PromoDemoScript.holdRequest(object, onComplete, onCompleteTimestamp)) {
            Log.d(TAG, "held request " + object.getClass().getSimpleName() + " (script: confirmSentMessages)");
            return token;
        }
        TLObject response = PromoDemoQuote.respond(object);
        if (response == null) {
            response = PromoDemoNoForwards.respond(object); // pm_noforwards: the toggle's service message
        }
        if (response == null) {
            response = PromoDemoNoAds.respond(object); // no_ads: the channel's sponsored message
        }
        if (response == null) {
            response = PromoDemoLastSeen.respond(object); // last_seen: the privacy screens, the outbox read date
        }
        long wallpapersDelay = -1;
        if (response == null) {
            response = PromoDemoWallpapers.respond(object); // wallpapers: the chat themes, the chat wallpaper's upload
            wallpapersDelay = response != null ? PromoDemoWallpapers.lastDelayMs : -1;
        }
        if (response == null) {
            response = PromoDemoGifts.respond(object); // gifts: saved gifts, catalogue, upgrade, resale
        }
        if (response == null) {
            response = PromoDemoEmojiStatus.respond(object); // emoji_status: the picker's default statuses
        }
        if (response == null) {
            response = PromoDemoFolderTags.respond(object); // the folder_tags clip's dialog filters
        }
        if (response == null) {
            response = PromoDemoBusinessHours.respond(object); // a business profile: posts, media counters, timezones
        }
        if (response == null) {
            response = PromoDemoAway.respond(object); // the greeting sticker (messages.getStickers for the greeting emoticon)
        }
        if (response == null) {
            response = PromoDemoBusinessLinks.respond(object); // business_links: the links, create / resolve, phone privacy
        }
        if (response == null) {
            response = PromoDemoBots.respond(object); // business_bots: bot search, connected bots, the header's sticker set
        }
        if (response == null) {
            response = PromoDemoQuickReplies.respond(object); // quick_replies: the shortcuts, their sends, AnimatedEmojies
        }
        long latencyMs = wallpapersDelay;
        if (response == null) {
            response = PromoDemoVoice.respond(object); // voice_to_text: transcripts after their own delay, the 👍 reaction set
            if (response != null) {
                latencyMs = PromoDemoVoice.lastDelayMs;
            }
        }
        if (response == null) {
            response = PromoDemoAiCompose.respond(object); // ai_compose: the AI Editor's styles and scripted results
            if (response != null) {
                latencyMs = PromoDemoAiCompose.lastDelayMs;
                if (PromoDemoAiStream.deliver(onComplete, onCompleteTimestamp)) {
                    return token; // ai_compose (stage 2): the result streams in as several answers on the demo clock
                }
            }
        }
        if (response == null) {
            response = PromoDemoMessagePrivacy.respond(object); // message_privacy: the Stars balance, the requirements to contact
            if (response != null) {
                latencyMs = 0;
            }
        }
        if (response == null) {
            response = PromoDemoTranslations.respond(object); // translations: the canned translations after their latency
            if (response != null) {
                latencyMs = PromoDemoTranslations.lastDelayMs;
            }
        }
        if (response == null) {
            response = PromoDemoMessageEffects.respond(object); // effects: the clip's message effects, staged from its manifest
            if (response != null) {
                latencyMs = 0;
            }
        }
        if (response == null) {
            response = PromoDemoSavedTags.respond(object); // saved_tags: the Saved Messages tags with their counts and titles
            if (response != null) {
                latencyMs = 0;
            }
        }
        if (response == null && object instanceof TLRPC.TL_photos_getUserPhotos && getSeeder() != null) {
            // animated_userpics: a video avatar's profile gallery (the current photo + "profilePhotos")
            final TLRPC.InputUser u = ((TLRPC.TL_photos_getUserPhotos) object).user_id;
            final TLRPC.TL_photos_photos photos = u != null ? getSeeder().userPhotos(u.user_id) : null;
            if (photos != null && ((TLRPC.TL_photos_getUserPhotos) object).offset == 0) {
                Log.i(TAG, "photos.getUserPhotos(" + u.user_id + "): " + photos.photos.size() + " photos");
                response = photos;
            }
        }
        if (response == null) {
            Log.d(TAG, "swallowed request " + object.getClass().getSimpleName());
            return token;
        }
        // like a reply from the network thread, after the demo's latency (in slow motion as well)
        Log.d(TAG, "answering request " + object.getClass().getSimpleName() + " with " + response.getClass().getSimpleName());
        final TLObject answer = response;
        org.telegram.messenger.Utilities.stageQueue.postRunnable(() -> {
            if (onComplete != null) {
                onComplete.run(answer, null);
            } else if (onCompleteTimestamp != null) {
                onCompleteTimestamp.run(answer, null, android.os.SystemClock.elapsedRealtime());
            }
        }, latencyMs >= 0 ? latencyMs : scaledDuration(PromoDemoQuote.latencyMs(object)));
        return token;
    }

    public static TL_stories.TL_stories_allStories storiesResponse(int account) {
        return seeder != null ? seeder.buildStoriesResponse() : null;
    }

    private static File resolveProfile(Context app, String value) {
        File f = new File(value);
        if (f.isAbsolute()) {
            return f.isDirectory() ? new File(f, "profile.json") : f;
        }
        // staged by tools/promo-demo/stories/device-setup.sh via `run-as` into the app's private files dir: "<dir name>"
        // (its profile.json) or "<dir name>/<file>" (a named profile; a system property holds 91 bytes at most, which an
        // absolute path of a long clip name exceeds)
        final String rel = value.contains("/") ? value : value + "/profile.json";
        File internal = new File(new File(app.getFilesDir(), "promo-demo"), rel);
        if (internal.exists()) {
            return internal;
        }
        File ext = app.getExternalFilesDir(null);
        if (ext == null) {
            return internal;
        }
        File external = new File(new File(ext, "promo-demo"), rel);
        return external.exists() ? external : internal;
    }

    public static String systemProperty(String key) {
        try {
            Class<?> cls = Class.forName("android.os.SystemProperties");
            Object v = cls.getMethod("get", String.class, String.class).invoke(null, key, "");
            return v == null ? "" : v.toString().trim();
        } catch (Throwable e) {
            return "";
        }
    }

    static SharedPreferences prefs(Context ctx, String name) {
        return ctx.getSharedPreferences(name, Context.MODE_PRIVATE);
    }
}

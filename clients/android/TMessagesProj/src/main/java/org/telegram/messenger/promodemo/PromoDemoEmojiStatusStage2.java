package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.DialogObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.utils.Choreographer60FpsContent;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.SimpleTextView;
import org.telegram.ui.Cells.DialogCell;
import org.telegram.ui.Cells.UserCell;
import org.telegram.ui.Components.AnimatedEmojiDrawable;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.Components.RLottieNative;
import org.telegram.ui.Components.RecyclerListView;
import org.telegram.ui.DialogsActivity;
import org.telegram.ui.ProfileActivity;

import java.util.ArrayList;
import java.util.Random;

/**
 * emoji_status, stage 2 (DECISIONS 59 Android, 14, 4, 6; pipeline/stage2/emoji_status/android/BRIEF.md).
 * <ul>
 * <li>Profile {@code "statusPreviewStatusBar": true}: the long-press preview ({@code SelectAnimatedEmojiDialog
 * .SelectStatusDurationDialog}) keeps the status bar instead of hiding it with FLAG_FULLSCREEN for its whole life
 * (the take lost clock, Wi-Fi and battery on f420-f520).</li>
 * <li>Command {@code statusQuietReset {peers: [names]}}: the contacts' statuses cleared WITHOUT the swap animation, and
 * every chat-list row re-reads its status at once. The warm-up's last beats left the rows holding the statuses (the
 * chat list is paused behind the chat and DialogsActivity.updateVisibleRows returns while paused), so in the take the
 * list arrived with the statuses already set and the first setEmojiStatus beat flipped Roxanne and Roberto back to
 * the star (stage 1, f704-f760). Also parses the burst's Lottie, so no burst pays for it.</li>
 * <li>Command {@code statusBurst {peer, where: "chatList" | "members", sizeDp 60, rate 1, particles 7, seed}}: the app's
 * own status-set effect (AnimatedStatusView.animateChange: the bundled {@code custom_emoji_reaction} Lottie plus 7
 * copies of the status emoji, AnimatedEmojiEffect's particle law) around the status of a chat-list row or of a member
 * row of the open profile, stepped on the clip clock (the product's copies step per real frame and its effect is
 * removed after 2.5 s of wall time: in a 5x take it shows for 30 frames). Drawn in the row's list overlay, so a
 * screen pushed over the list covers it. Peer {@code "me"} = the account.</li>
 * <li>Command {@code statusReturn {step: "cover", tab, peers, wait}} then {@code {step: "slide", duration}}: the ending.
 * A picture of the window covers the screen, under it the statuses are reset, the screens above the main tabs go and
 * the tab {@code tab} is selected; the slide step moves the picture off to the right on the old clip's curve (old
 * f1140-f1166: EASE_OUT_QUINT, 0.5 s), uncovering the real start screen.</li>
 * </ul>
 */
public final class PromoDemoEmojiStatusStage2 {

    private PromoDemoEmojiStatusStage2() {
    }

    /** Profile "statusPreviewStatusBar": the status duration preview keeps the status bar (SelectAnimatedEmojiDialog). */
    public static boolean keepStatusBar() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null && p.raw.optBoolean("statusPreviewStatusBar", false);
    }

    /** Script commands statusQuietReset, statusBurst, statusReturn (script thread). */
    static void command(String name, JSONObject params) {
        final JSONObject p = params != null ? params : new JSONObject();
        switch (name) {
            case "statusQuietReset":
                quietReset(p);
                break;
            case "statusBurst":
                burst(p);
                break;
            case "statusReturn":
                statusReturn(p);
                break;
            default:
                throw new PromoDemoTargets.NotFound("PromoDemoEmojiStatusStage2: unknown command '" + name + "'");
        }
    }

    // ---------------------------------------------------------------- statuses without the swap

    private static void quietReset(JSONObject p) {
        final ArrayList<String> peers = names(p.optJSONArray("peers"));
        burstLottie();
        final Integer rows = PromoDemoScript.ui(() -> {
            for (String peer : peers) {
                clearSilently(peer);
            }
            return rebindChatList();
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "statusQuietReset", "peers", String.valueOf(peers), "rows", rows));
    }

    /** UI thread: the user's status emptied as PromoDemoEmojiStatus does, but no updateInterfaces (nothing animates). */
    private static void clearSilently(String peer) {
        final int account = UserConfig.selectedAccount;
        final long uid = "me".equals(peer) ? UserConfig.getInstance(account).getClientUserId() : PromoDemoScript.dialogId(peer);
        final MessagesController mc = MessagesController.getInstance(account);
        final TLRPC.User u = mc.getUser(uid);
        if (u == null) {
            throw new PromoDemoTargets.NotFound("statusQuietReset: no user " + peer);
        }
        u.emoji_status = new TLRPC.TL_emojiStatusEmpty();
        u.flags |= 1 << 30;
        mc.putUser(u, false, true);
        if (u.self) {
            UserConfig.getInstance(account).setCurrentUser(u);
        }
    }

    /**
     * UI thread: every row of the chat list re-reads its user's status without the swap animation, also while
     * DialogsActivity is paused (its own updateVisibleRows returns then). Returns the rows updated, -1 = no chat list.
     */
    static int rebindChatList() {
        final DialogsActivity d = PromoDemoTargets.dialogs();
        final RecyclerListView list = d != null ? d.promoDemoListView() : null;
        if (list == null) {
            return -1;
        }
        int n = 0;
        for (int i = 0; i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof DialogCell) {
                ((DialogCell) child).update(MessagesController.UPDATE_MASK_EMOJI_STATUS, false);
                n++;
            }
        }
        return n;
    }

    private static ArrayList<String> names(JSONArray a) {
        final ArrayList<String> out = new ArrayList<>();
        for (int i = 0; a != null && i < a.length(); i++) {
            final String s = a.optString(i, null);
            if (s != null && !s.isEmpty()) {
                out.add(s);
            }
        }
        return out;
    }

    // ---------------------------------------------------------------- the status-set burst

    private static RLottieNative lottie;
    /** UI thread only. */
    private static final ArrayList<Burst> running = new ArrayList<>();
    private static volatile int runningCount;

    /** The bundled burst (res/raw/custom_emoji_reaction.json, 60 fps, 89 frames), parsed once on the script thread. */
    private static synchronized RLottieNative burstLottie() {
        if (lottie == null || lottie.isRecycled()) {
            final String json = AndroidUtilities.readRes(R.raw.custom_emoji_reaction);
            lottie = json != null ? RLottieNative.createFromRawJson(json) : null;
            if (lottie == null) {
                throw new PromoDemoTargets.NotFound("statusBurst: res/raw/custom_emoji_reaction did not parse");
            }
        }
        return lottie;
    }

    private static void burst(JSONObject p) {
        final String peer = p.optString("peer", null);
        if (peer == null || peer.isEmpty()) {
            throw new PromoDemoTargets.NotFound("statusBurst needs params.peer");
        }
        final String where = p.optString("where", "chatList");
        final boolean call = "call".equals(where); // DECISIONS 60: a participant row of the open video chat (PromoDemoVideoChat)
        final boolean members = call || "members".equals(where);
        final int size = AndroidUtilities.dp((float) p.optDouble("sizeDp", 60));
        final double rate = Math.max(0.1, p.optDouble("rate", 1.0));
        final int count = Math.max(0, Math.min(16, p.optInt("particles", 7)));
        final long seed = p.has("seed") ? p.optLong("seed") : (peer + (call ? "/call" : members ? "/members" : "/chatList")).hashCode();
        final RLottieNative animation = burstLottie();
        final long uid = "me".equals(peer) ? UserConfig.getInstance(UserConfig.selectedAccount).getClientUserId() : PromoDemoScript.dialogId(peer);
        final String placed = PromoDemoScript.ui(() -> {
            final org.telegram.ui.ProfileActivity profile = "profile".equals(where) ? PromoDemoTargets.profile() : null;
            final View cell = profile != null ? profile.getFragmentView() : call ? PromoDemoVideoChat.callRow(uid) : members ? memberRow(uid) : chatListRow(uid);
            if (cell == null || !(cell.getParent() instanceof View)) {
                throw new PromoDemoTargets.NotFound("statusBurst: no " + (call ? "video chat" : members ? "member" : "chat list") + " row of " + peer + " on screen");
            }
            final long documentId = DialogObject.getEmojiStatusDocumentId(uid);
            if (documentId == 0) {
                throw new PromoDemoTargets.NotFound("statusBurst: " + peer + " has no emoji status");
            }
            final Burst b = new Burst((View) cell.getParent(), cell, members, documentId, animation, size, rate, count, seed);
            b.profile = profile;
            b.start();
            return b.where();
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "statusBurst", "peer", peer, "where", where, "at", placed,
                "sizePx", size, "rate", rate, "particles", count));
    }

    /** UI thread: the chat list row of the dialog, or null. */
    @Nullable
    private static View chatListRow(long uid) {
        final DialogsActivity d = PromoDemoTargets.dialogs();
        final RecyclerListView list = d != null ? d.promoDemoListView() : null;
        if (list == null) {
            return null;
        }
        for (int i = 0; i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof DialogCell && ((DialogCell) child).getDialogId() == uid) {
                return child;
            }
        }
        return null;
    }

    /** UI thread: the member row of the user on the open (group) profile, or null. */
    @Nullable
    private static View memberRow(long uid) {
        final ProfileActivity profile = PromoDemoTargets.profile();
        final RecyclerListView list = profile != null ? profile.getListView() : null;
        if (list == null) {
            return null;
        }
        for (int i = 0; i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof UserCell && ((UserCell) child).getDialogId() == uid) {
                return child;
            }
        }
        return null;
    }

    /** UI thread: every running burst removed (the ending's picture must not freeze one). */
    private static void clearBursts() {
        for (Burst b : new ArrayList<>(running)) {
            b.finish();
        }
    }

    /**
     * AnimatedStatusView.animateChange's effect (AnimatedEmojiEffect.createFrom(drawable, false, true)): the burst Lottie
     * in a sizeDp square centred on the status, under 7 copies of the status emoji that leave the centre (AnimatedEmojiEffect
     * .Particle: x eased out to a spot of the square, y up into its top half for 30 % then falling one square down, size
     * 1.5-2x, fade-in over 20 %, fade-out below 80 % of the square, ±20° tilt, random mirror), 1800 / 1.75 ms each. Here
     * clip frame k (counted on the 60 fps content clock from the take's t0, mid-slot as PromoDemoAiStream's burst)
     * drives everything: Lottie frame k × rate, particle progress (k + 1) / 61.7; the particles' layout comes from a
     * seeded Random, so every take draws the same burst.
     */
    private static final class Burst extends Drawable {

        private static final float PARTICLE_FRAMES = 1800f / 1.75f / (1000f / 60f);

        private final View host, cell;
        private org.telegram.ui.ProfileActivity profile;
        private final boolean member;
        private final AnimatedEmojiDrawable emoji;
        private final RLottieNative animation;
        private final Bitmap bitmap;
        private final int size, frames;
        private final double rate;
        private final float[] fromX, fromY, toX, toY1, toY2, fromSize, toSize, rotation;
        private final boolean[] mirror;
        private final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG);
        private final Rect dst = new Rect();
        private final int[] at = new int[2], own = new int[2];
        private final float[] centre = new float[2];
        private Choreographer60FpsContent.FrameCallback tick;
        private long n0 = Long.MIN_VALUE;
        private int k = -1, rendered = -1;
        private boolean done;

        Burst(View host, View cell, boolean member, long documentId, RLottieNative animation, int size, double rate, int count, long seed) {
            this.host = host;
            this.cell = cell;
            this.member = member;
            this.animation = animation;
            this.size = size;
            this.rate = rate;
            frames = Math.max(1, animation.getFrameCount());
            bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
            emoji = AnimatedEmojiDrawable.make(UserConfig.selectedAccount, AnimatedEmojiDrawable.CACHE_TYPE_KEYBOARD, documentId);
            fromX = new float[count];
            fromY = new float[count];
            toX = new float[count];
            toY1 = new float[count];
            toY2 = new float[count];
            fromSize = new float[count];
            toSize = new float[count];
            rotation = new float[count];
            mirror = new boolean[count];
            final Random r = new Random(seed);
            final float w = size, h = size;
            for (int i = 0; i < count; i++) {
                // AnimatedEmojiEffect.Particle.generate(): the farthest of 20 random spots from the particles before it
                float bestDistance = 0, bestX = w * pct(r), bestY = h * 0.5f * pct(r);
                for (int t = 0; t < 20; t++) {
                    final float rx = w * pct(r), ry = h * 0.5f * pct(r);
                    float minDistance = Integer.MAX_VALUE;
                    for (int j = 0; j < i; j++) {
                        final float dx = toX[j] - rx, dy = toY1[j] - ry;
                        minDistance = Math.min(minDistance, dx * dx + dy * dy);
                    }
                    if (minDistance > bestDistance) {
                        bestDistance = minDistance;
                        bestX = rx;
                        bestY = ry;
                    }
                }
                toX[i] = bestX;
                fromX[i] = w * 0.5f;
                fromY[i] = h * 0.45f + h * 0.1f * pct(r);
                fromSize[i] = w * 0.05f + w * 0.1f * pct(r);
                toSize[i] = fromSize[i] * (1.5f + 0.5f * pct(r));
                toY1[i] = bestY;
                toY2[i] = bestY + h;
                mirror[i] = r.nextBoolean();
                rotation[i] = 20 * ((r.nextInt() % 100) / 100f);
            }
        }

        private static float pct(Random r) {
            return Math.abs(r.nextInt() % 100) / 100f;
        }

        private static float clamp01(float v) {
            return v < 0 ? 0 : (v > 1 ? 1 : v);
        }

        /** UI thread. */
        void start() {
            emoji.addView(host);
            setBounds(0, 0, Math.max(1, host.getWidth()), Math.max(1, host.getHeight()));
            host.getOverlay().add(this);
            running.add(this);
            runningCount = running.size();
            final double tickMs = 1000.0 / 60 * PromoDemo.timeScale();
            final long base = PromoDemoScript.clipT0();
            tick = frameTimeNanos -> {
                if (done) {
                    return;
                }
                final long n = (long) Math.floor((frameTimeNanos / 1_000_000L - base) / tickMs + 0.5);
                if (n0 == Long.MIN_VALUE) {
                    n0 = n;
                }
                k = (int) (n - n0);
                final int f = (int) Math.floor(k * rate);
                final float p = Math.min(1f, (k + 1) / 22f);
            float bounce = 1f;
            if (p < 0.35f) {
                final float u = p / 0.35f;
                bounce = 1f + 0.65f * CubicBezierInterpolator.EASE_OUT_QUINT.getInterpolation(u);
            } else if (p < 1f) {
                final float u = (p - 0.35f) / 0.65f;
                final float ease = CubicBezierInterpolator.EASE_BOTH.getInterpolation(u);
                bounce = 1.65f - 0.65f * ease;
            }
            if (!member && cell instanceof DialogCell) {
                final View status = ((DialogCell) cell).promoDemoEmojiStatusView();
                if (status != null) {
                    status.setPivotX(status.getWidth() / 2f);
                    status.setPivotY(status.getHeight() / 2f);
                    status.setScaleX(bounce);
                    status.setScaleY(bounce);
                }
            }
            if (f >= frames && k + 1 >= PARTICLE_FRAMES) {
                    finish();
                    return;
                }
                if (f < frames && f != rendered && animation.getFrame(f, bitmap, true) >= 0) {
                    rendered = f;
                }
                final Rect b = getBounds();
                if (b.width() != host.getWidth() || b.height() != host.getHeight()) {
                    setBounds(0, 0, Math.max(1, host.getWidth()), Math.max(1, host.getHeight()));
                }
                invalidateSelf();
            };
            Choreographer60FpsContent.getInstance().addFrameCallback(tick, 60);
        }

        /** UI thread; idempotent. */
        void finish() {
            if (done && tick == null) {
                return;
            }
            done = true;
            final Choreographer60FpsContent.FrameCallback t = tick;
            tick = null;
            // not from inside the content clock's own dispatch loop (PromoDemoAiStream.Burst.finish does the same)
            AndroidUtilities.runOnUIThread(() -> {
                if (t != null) {
                    Choreographer60FpsContent.getInstance().removeFrameCallback(t);
                }
                if (!member && cell instanceof DialogCell) {
                    final View status = ((DialogCell) cell).promoDemoEmojiStatusView();
                    if (status != null) {
                        status.setScaleX(1f);
                        status.setScaleY(1f);
                    }
                }
                host.getOverlay().remove(this);
                emoji.removeView(host);
                host.invalidate();
                running.remove(this);
                runningCount = running.size();
            });
        }

        /** The status centre in the host's coordinates (where the burst is drawn), false when the row cannot show it. */
        private boolean locate() {
            if (!cell.isAttachedToWindow() || cell.getParent() != host) {
                return false;
            }
            host.getLocationInWindow(own);
            if (profile != null) {
                // Re-evaluate the icon center while the native picker collapses and the name relayouts.
                final float[] center = profile.promoDemoNameStatusCenter();
                if (center == null) return false;
                centre[0] = center[0] - own[0];
                centre[1] = center[1] - own[1];
            } else if (member) {
                final SimpleTextView name = nameView((ViewGroup) cell);
                if (name == null) {
                    return false;
                }
                name.getLocationInWindow(at);
                centre[0] = at[0] - own[0] + name.rightDrawableX * name.getScaleX();
                centre[1] = at[1] - own[1] + name.rightDrawableY * name.getScaleY();
            } else {
                final View status = ((DialogCell) cell).promoDemoEmojiStatusView();
                if (status == null || status.getWidth() <= 0 || status.getVisibility() != View.VISIBLE) {
                    return false;
                }
                status.getLocationInWindow(at);
                centre[0] = at[0] - own[0] + status.getWidth() * status.getScaleX() / 2f;
                centre[1] = at[1] - own[1] + status.getHeight() * status.getScaleY() / 2f;
            }
            return true;
        }

        /** UserCell's name line: the SimpleTextView whose right drawable is the status (UserCell.update). */
        @Nullable
        private static SimpleTextView nameView(ViewGroup cell) {
            for (int i = 0; i < cell.getChildCount(); i++) {
                final View child = cell.getChildAt(i);
                if (child instanceof SimpleTextView && ((SimpleTextView) child).getRightDrawable() instanceof AnimatedEmojiDrawable.SwapAnimatedEmojiDrawable) {
                    return (SimpleTextView) child;
                }
            }
            return null;
        }

        /** For the log: the status centre in screen dp at the start. */
        String where() {
            if (!locate()) {
                return "not drawn yet";
            }
            return Math.round((centre[0] + own[0]) / AndroidUtilities.density) + "," + Math.round((centre[1] + own[1]) / AndroidUtilities.density);
        }

        @Override
        public void draw(@NonNull Canvas canvas) {
            if (done || k < 0 || !locate()) {
                return;
            }
            final float left = centre[0] - size / 2f, top = centre[1] - size / 2f;
            final int f = (int) Math.floor(k * rate);
            if (f < frames && rendered >= 0) {
                dst.set(Math.round(left), Math.round(top), Math.round(left) + size, Math.round(top) + size);
                canvas.drawBitmap(bitmap, null, dst, paint);
            }
            final float progress = Math.min(1f, (k + 1) / PARTICLE_FRAMES);
            if (progress >= 1f || fromX.length == 0) {
                return;
            }
            canvas.save();
            canvas.translate(left, top);
            for (int i = 0; i < fromX.length; i++) {
                drawParticle(canvas, i, progress);
            }
            canvas.restore();
        }

        /** AnimatedEmojiEffect.Particle.draw(), progress given. */
        private void drawParticle(Canvas canvas, int i, float progress) {
            final float eased = CubicBezierInterpolator.EASE_OUT.getInterpolation(progress);
            final float cx = AndroidUtilities.lerp(fromX[i], toX[i], eased);
            final float cy = progress < 0.3f
                    ? AndroidUtilities.lerp(fromY[i], toY1[i], CubicBezierInterpolator.EASE_OUT.getInterpolation(progress / 0.3f))
                    : AndroidUtilities.lerp(toY1[i], toY2[i], CubicBezierInterpolator.EASE_IN.getInterpolation((progress - 0.3f) / 0.7f));
            final float s = AndroidUtilities.lerp(fromSize[i], toSize[i], eased);
            float out = 1f;
            final float bottom = size * 0.8f;
            if (cy > bottom) {
                out = 1f - clamp01((cy - bottom) / AndroidUtilities.dp(16));
            }
            final float half = s / 2f * out;
            if (half <= 0) {
                return;
            }
            canvas.save();
            if (mirror[i]) {
                canvas.scale(-1f, 1f, cx, cy);
            }
            canvas.rotate(rotation[i], cx, cy);
            emoji.setAlpha((int) (255 * out * clamp01(progress / 0.2f)));
            emoji.setBounds((int) (cx - half), (int) (cy - half), (int) (cx + half), (int) (cy + half));
            emoji.draw(canvas);
            emoji.setAlpha(255);
            canvas.restore();
        }

        @Override
        public void setAlpha(int alpha) {
        }

        @Override
        public void setColorFilter(@Nullable ColorFilter colorFilter) {
        }

        @Override
        public int getOpacity() {
            return PixelFormat.TRANSLUCENT;
        }
    }

    // ---------------------------------------------------------------- the ending

    /** The picture laid over the window by step "cover", slid away by step "slide" (UI thread). */
    private static View cover;

    private static void statusReturn(JSONObject p) {
        final String step = p.optString("step", "cover");
        if ("slide".equals(step)) {
            final long ms = Math.round(p.optDouble("duration", 0.5) * 1000);
            final Boolean slid = PromoDemoScript.ui(() -> {
                final View c = cover;
                cover = null;
                if (c == null) {
                    return false;
                }
                // ViewPropertyAnimator: clip ms, the device's animator scale stretches it with the take
                // DECISIONS 60: after a call picture the light icons stay until the picture is half off the screen
                final boolean releaseBar = PromoDemoVideoChat.isHoldingStatusBar();
                if (releaseBar) {
                    PromoDemoVideoChat.holdLightStatusBar(true);
                }
                final android.animation.ValueAnimator.AnimatorUpdateListener release = releaseBar ? a -> {
                    if (a.getAnimatedFraction() >= 0.5f) {
                        PromoDemoVideoChat.holdLightStatusBar(false);
                    }
                } : null;
                c.animate().translationX(c.getWidth()).setDuration(ms).setInterpolator(
                    VisualClock.option("pickerMotion",0)>0 ? new android.view.animation.PathInterpolator(.24f,.02f,.20f,1f) : CubicBezierInterpolator.EASE_OUT_QUINT)
                        .setUpdateListener(release)
                        .withEndAction(() -> {
                            PromoDemoVideoChat.holdLightStatusBar(false);
                            if (c.getParent() instanceof ViewGroup) {
                                ((ViewGroup) c.getParent()).removeView(c);
                            }
                        }).start();
                return true;
            });
            if (!Boolean.TRUE.equals(slid)) {
                throw new PromoDemoTargets.NotFound("statusReturn slide: no cover (the cover step failed or did not run)");
            }
            PromoDemoScript.log(PromoDemoScript.obj("event", "statusReturn", "step", "slide", "ms", ms));
            return;
        }
        // step "cover": wait for the last burst, then the picture, then the start state under it
        final long waitUntil = SystemClock.uptimeMillis() + PromoDemo.scaledDuration(Math.round(p.optDouble("wait", 0.5) * 1000));
        while (runningCount > 0 && SystemClock.uptimeMillis() < waitUntil) {
            SystemClock.sleep(8);
        }
        final int unfinished = runningCount;
        PromoDemoScript.ui(() -> {
            clearBursts();
            return null;
        });
        final long t = SystemClock.uptimeMillis();
        // DECISIONS 60: "source": "call" = the picture is the video chat screen (its own window), and the call is left
        // under it before the reset below (PromoDemoVideoChat.endUnderCover)
        final boolean fromCall = "call".equals(p.optString("source", ""));
        final View c = fromCall ? PromoDemoVideoChat.coverWithCall() : PromoDemoScript.coverWindow();
        if (c == null) {
            throw new PromoDemoTargets.NotFound("statusReturn: the window picture failed" + (fromCall ? " (no call screen open?)" : ""));
        }
        if (fromCall) {
            PromoDemoVideoChat.endUnderCover();
        }
        final ArrayList<String> peers = names(p.optJSONArray("peers"));
        if (!peers.isEmpty()) {
            final JSONArray list = new JSONArray();
            for (String peer : peers) {
                list.put(PromoDemoScript.obj("peer", peer));
            }
            PromoDemoEmojiStatus.command(PromoDemoScript.obj("peers", list)); // cleared with updateInterfaces: hidden now
        }
        final String tab = p.optString("tab", "profile");
        final Integer rows = PromoDemoScript.ui(() -> {
            cover = c;
            PromoDemoWindows.dismissAll();
            PromoDemoScript.popToRoot();
            final int n = rebindChatList();
            PromoDemoScript.selectTab(tab);
            if (fromCall) {
                PromoDemoVideoChat.holdLightStatusBar(true); // re-asserted after the tab switch re-applied its own
            }
            return n;
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "statusReturn", "step", "cover", "coverMs", SystemClock.uptimeMillis() - t,
                "burstsLeft", unfinished, "peers", String.valueOf(peers), "tab", tab, "rows", rows));
    }
}

package org.telegram.messenger.promodemo;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ImageLoader;
import org.telegram.messenger.Utilities;
import org.telegram.messenger.utils.Choreographer60FpsContent;
import org.telegram.tgnet.RequestDelegate;
import org.telegram.tgnet.RequestDelegateTimestamp;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.Components.AIEditorAlert;
import org.telegram.ui.Components.RLottieNative;
import org.telegram.ui.LaunchActivity;

import java.io.File;
import java.util.ArrayList;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * ai_compose, stage 2 (DECISIONS 43): the AI Editor's results stream in as the old clip's did, and the burst around ✨.
 * Everything here acts only with the ai_compose profile ({@link PromoDemoAiCompose#active()}).
 * <ul>
 * <li><b>Stream.</b> An {@code aiEditor.aiResponses[]} entry with {@code "stream"} is answered as several partial
 * {@code composedMessageWithAI} answers of the SAME request on the demo clock (the AI Editor's callback simply runs again
 * with a longer text: AIEditorAlert.request() sets styledText / fixedText and calls adapter.update(true) each time).
 * Style: {@code {"by": "word", "ms": 1800, "minLines": 3}} — word i arrives at latencyMs + ms × (its first char / text
 * length); while it streams the result card keeps {@code minLines} lines and hides its copy button (TranslateAlert3.Text
 * hook), the last word is the full answer. Fix: {@code {"by": "diff", "stepsMs": [250, …]}} — first the text with no
 * correction (every {@code diff} word reverted to its {@code old}), then one more correction with its diff mark per step,
 * {@code stepsMs} after the first answer; {@code diff} must be in offset order. A newer request ends a running stream.</li>
 * <li><b>Sheet growth.</b> The sheet is bottom-anchored and jumps to a taller content in one frame
 * (BottomSheet.ContainerView.onLayout); a result card that grows within 300 clip ms of a streamed answer calls
 * {@code smoothContainerViewLayout()} — the product's own eased slide (keyboardDuration, animator-scaled).</li>
 * <li><b>Burst.</b> Script command {@code aiBurst {path, from, to, rate, sizeDp, anchor:[x,y], mirror, dxDp, dyDp,
 * fadeFrames}} arms a Lottie overlay; it plays at the ✨ button's next pop (ChatActivityEnterView.showAiButton(true)),
 * centred on the button with the canvas point {@code anchor} (fractions; mirrored when {@code mirror}), frames
 * {@code from..to} at {@code rate} Lottie frames per clip frame on the 60 fps content clock (stepping mid-slot from the
 * take's t0), the last {@code fadeFrames} clip frames fading out; then it removes itself. One pop per arm.</li>
 * </ul>
 */
public final class PromoDemoAiStream {

    private static final String TAG = PromoDemo.TAG;

    private PromoDemoAiStream() {
    }

    // ---------------------------------------------------------------- the streamed results

    private static final class Step {
        final long delayMs; // real ms after the request
        final TLRPC.TL_composedMessageWithAI answer;
        final boolean last;

        Step(long delayMs, TLRPC.TL_composedMessageWithAI answer, boolean last) {
            this.delayMs = delayMs;
            this.answer = answer;
            this.last = last;
        }
    }

    private static ArrayList<Step> planned;
    private static int plannedMinLines;
    private static volatile int generation;
    private static volatile boolean streaming;
    private static volatile int minLines;
    private static volatile long smoothUntil;

    /** PromoDemoAiCompose.respond (messages.composeMessageWithAI): the partial answers of this request, if it streams. */
    static void plan(JSONObject match, String mode, TLRPC.TL_composedMessageWithAI full) {
        generation++; // a stream still running for an earlier request stops here
        planned = null;
        streaming = false;
        minLines = 0;
        final JSONObject stream = match != null ? match.optJSONObject("stream") : null;
        if (stream == null || full == null || full.result_text == null || full.result_text.text == null) {
            return;
        }
        final long latency = match.optLong("latencyMs", 500);
        final ArrayList<Step> steps = new ArrayList<>();
        if ("fix".equals(mode)) {
            final JSONArray diff = match.optJSONArray("diff");
            final JSONArray at = stream.optJSONArray("stepsMs");
            if (diff == null || at == null || at.length() == 0) {
                return;
            }
            final String text = match.optString("text", "");
            for (int k = 0; k <= diff.length(); k++) {
                final boolean last = k == diff.length();
                final long ms = latency + (k == 0 ? 0 : at.optLong(Math.min(k, at.length()) - 1));
                steps.add(new Step(PromoDemo.scaledDuration(ms), last ? full : fixStep(text, diff, k), last));
            }
        } else {
            final String text = full.result_text.text;
            final long span = stream.optLong("ms", 1000);
            final Matcher m = Pattern.compile("\\S+").matcher(text);
            final ArrayList<int[]> words = new ArrayList<>();
            while (m.find()) {
                words.add(new int[]{m.start(), m.end()});
            }
            for (int i = 0; i < words.size(); i++) {
                final boolean last = i == words.size() - 1;
                final double u = (double) words.get(i)[0] / Math.max(1, text.length());
                final long ms = latency + (long) (span * (text.length() > 100 ? .73 * Math.pow(u, 1.48) + .27 * Math.pow(u, 19) : Math.pow(u, 1.19)));
                steps.add(new Step(PromoDemo.scaledDuration(ms), last ? full : prefix(full.result_text, words.get(i)[1]), last));
            }
        }
        planned = steps.isEmpty() ? null : steps;
        plannedMinLines = stream.optInt("minLines", 0);
    }

    /** PromoDemo.handleRequest, right after respond(): posts the planned answers; false = answer once as before. */
    static boolean deliver(RequestDelegate onComplete, RequestDelegateTimestamp onCompleteTimestamp) {
        final ArrayList<Step> steps = planned;
        planned = null;
        if (steps == null) {
            return false;
        }
        final int gen = generation;
        final int lines = plannedMinLines;
        for (Step s : steps) {
            Utilities.stageQueue.postRunnable(() -> {
                if (gen != generation) {
                    return; // a newer request (another style, emojify, another tab) took over
                }
                streaming = !s.last;
                minLines = s.last ? 0 : lines;
                smoothUntil = SystemClock.uptimeMillis() + PromoDemo.scaledDuration(300);
                if (onComplete != null) {
                    onComplete.run(s.answer, null);
                } else if (onCompleteTimestamp != null) {
                    onCompleteTimestamp.run(s.answer, null, SystemClock.elapsedRealtime());
                }
            }, s.delayMs);
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "compose stream", "steps", steps.size(),
                "firstMs", steps.get(0).delayMs / PromoDemo.timeScale(), "lastMs", steps.get(steps.size() - 1).delayMs / PromoDemo.timeScale()));
        return true;
    }

    private static TLRPC.TL_composedMessageWithAI prefix(TLRPC.TL_textWithEntities full, int end) {
        final TLRPC.TL_textWithEntities t = new TLRPC.TL_textWithEntities();
        t.text = full.text.substring(0, end);
        for (TLRPC.MessageEntity e : full.entities) {
            if (e.offset + e.length <= end) {
                t.entities.add(e);
            }
        }
        final TLRPC.TL_composedMessageWithAI r = new TLRPC.TL_composedMessageWithAI();
        r.result_text = t;
        return r;
    }

    /** Fix step k: corrections 0..k-1 applied with their marks, the later ones still the typed words ({@code old}). */
    private static TLRPC.TL_composedMessageWithAI fixStep(String text, JSONArray diff, int k) {
        String s = text;
        for (int i = diff.length() - 1; i >= k; i--) {
            final JSONObject d = diff.optJSONObject(i);
            if (d == null) {
                continue;
            }
            final int off = d.optInt("offset"), len = d.optInt("length");
            if (off < 0 || off + len > s.length()) {
                continue;
            }
            s = s.substring(0, off) + d.optString("old", "") + s.substring(off + len);
        }
        final TLRPC.TL_textWithEntities plain = new TLRPC.TL_textWithEntities();
        plain.text = s;
        final TLRPC.TL_textWithEntities marked = new TLRPC.TL_textWithEntities();
        marked.text = s;
        for (int i = 0; i < k && i < diff.length(); i++) {
            final JSONObject d = diff.optJSONObject(i);
            if (d == null) {
                continue;
            }
            final TLRPC.MessageEntity me;
            if ("insert".equals(d.optString("type"))) {
                me = new TLRPC.TL_messageEntityDiffInsert();
            } else {
                final TLRPC.TL_messageEntityDiffReplace rep = new TLRPC.TL_messageEntityDiffReplace();
                rep.old_text = d.optString("old", "");
                me = rep;
            }
            me.offset = d.optInt("offset");
            me.length = d.optInt("length");
            marked.entities.add(me);
        }
        final TLRPC.TL_composedMessageWithAI r = new TLRPC.TL_composedMessageWithAI();
        r.result_text = plain;
        r.diff_text = marked;
        r.flags |= 1;
        return r;
    }

    /** TranslateAlert3.Text.set: a result is streaming in (its copy button waits for the whole text). */
    public static boolean streaming() {
        return streaming && PromoDemoAiCompose.active();
    }

    /** TranslateAlert3.Text.set: the result card's minimum lines while it streams (0 = the app's). */
    public static int streamMinLines() {
        return streaming && PromoDemoAiCompose.active() ? minLines : 0;
    }

    /** TranslateAlert3.Text.onMeasure: a result card grew; right after a streamed answer the sheet slides instead of jumping. */
    public static void onResultGrew() {
        if (!PromoDemoAiCompose.active() || SystemClock.uptimeMillis() > smoothUntil) {
            return;
        }
        final java.lang.ref.WeakReference<AIEditorAlert> ref = AIEditorAlert.promoDemoCurrent;
        final AIEditorAlert alert = ref != null ? ref.get() : null;
        if (alert != null && alert.isShowing()) {
            alert.smoothContainerViewLayout();
        }
    }

    // ---------------------------------------------------------------- the burst around ✨

    private static JSONObject burstParams;
    private static RLottieNative burstAnimation;
    private static int burstSize;

    /** Script command aiBurst (script thread): parse the Lottie now (outside the clip: a lead beat), play at the next ✨ pop. */
    static void armBurst(JSONObject params) {
        final JSONObject p = params != null ? params : new JSONObject();
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final File file = profile != null ? profile.resolve(p.optString("path", "assets/ai-burst.tgs")) : null;
        if (file == null || !file.exists()) {
            throw new PromoDemoTargets.NotFound("aiBurst: no file " + file);
        }
        final int size = AndroidUtilities.dp((float) p.optDouble("sizeDp", 200));
        // parsed here, off the UI thread; each clip frame is then rendered synchronously in the 60 fps tick (RLottieNative:
        // RLottieDrawable's asynchronous decode state machine kept the previous frame on some ticks — one-frame holds in
        // the first take, f123-f154)
        final RLottieNative n = RLottieNative.createFromRawJson(ImageLoader.decompressGzip(file));
        if (n == null) {
            throw new PromoDemoTargets.NotFound("aiBurst: the Lottie did not parse: " + file);
        }
        PromoDemoScript.ui(() -> {
            if (burstAnimation != null) {
                burstAnimation.recycle();
            }
            burstAnimation = n;
            burstSize = size;
            burstParams = p;
            return null;
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "ai burst armed", "path", file.getName(), "frames", n.getFrameCount(), "sizePx", size));
    }

    /** ChatActivityEnterView.showAiButton(true), UI thread: the armed burst starts at the ✨ button. */
    public static void onAiButtonShown(View button) {
        final RLottieNative n = burstAnimation;
        final JSONObject p = burstParams;
        if (n == null || p == null || button == null || (!PromoDemoAiCompose.active() && VisualClock.option("richBurst",0)==0) || LaunchActivity.instance == null) {
            return;
        }
        burstAnimation = null;
        burstParams = null;
        final ViewGroup decor = (ViewGroup) LaunchActivity.instance.getWindow().getDecorView();
        final Burst b = new Burst(decor.getContext(), n, burstSize, p);
        b.setElevation(AndroidUtilities.dp(900));
        decor.addView(b, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        b.start(button);
    }

    private static final class Burst extends View {
        private final RLottieNative animation;
        private final Bitmap bitmap;
        private final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG);
        private final Rect dst = new Rect();
        private final int size;
        private final float anchorX, anchorY, dx, dy;
        private final boolean mirror;
        private final int from, to;
        private final double rate, fadeFrames;
        private final int[] at = new int[2], own = new int[2];
        private View button;
        private Choreographer60FpsContent.FrameCallback tick;
        private long n0 = Long.MIN_VALUE;
        private int frame = -1;
        private float alpha = 1f;
        private boolean done;

        Burst(Context context, RLottieNative animation, int size, JSONObject p) {
            super(context);
            this.animation = animation;
            this.size = size;
            bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
            final JSONArray a = p.optJSONArray("anchor");
            anchorX = a != null ? (float) a.optDouble(0, 0.5) : 0.5f;
            anchorY = a != null ? (float) a.optDouble(1, 0.5) : 0.5f;
            dx = AndroidUtilities.dp((float) p.optDouble("dxDp", 0));
            dy = AndroidUtilities.dp((float) p.optDouble("dyDp", 0));
            mirror = p.optBoolean("mirror", false);
            final int frames = Math.max(1, animation.getFrameCount());
            from = Math.max(0, Math.min(frames - 1, p.optInt("from", 0)));
            to = Math.max(from, Math.min(frames - 1, p.optInt("to", frames - 1)));
            rate = Math.max(0.05, p.optDouble("rate", 1.0));
            fadeFrames = Math.max(0, p.optDouble("fadeFrames", 0));
            setWillNotDraw(false);
        }

        void start(View button) {
            this.button = button;
            final double tickMs = 1000.0 / 60 * PromoDemo.timeScale();
            final long base = PromoDemoScript.clipT0();
            tick = frameTimeNanos -> {
                if (done) {
                    return;
                }
                final long nowMs = frameTimeNanos / 1_000_000L;
                // the clip frame due, stepping half a slot after the capture's slot (as playGreetingSticker's driver)
                final long n = (long) Math.floor((nowMs - base) / tickMs + 0.5);
                if (n0 == Long.MIN_VALUE) {
                    n0 = n;
                    PromoDemoScript.log(PromoDemoScript.obj("event", "ai burst", "clipFrame", n, "from", from, "to", to, "rate", rate, "sizePx", size));
                }
                final double pos = from + (n - n0) * rate;
                if (pos > to) {
                    finish();
                    return;
                }
                alpha = fadeFrames > 0 ? (float) Math.max(0, Math.min(1, (to - pos) / rate / fadeFrames)) : 1f;
                final int f = (int) Math.floor(pos);
                if (f != frame) {
                    // rendered now, synchronously (a 5x take gives the tick ~83 ms of real time), shown by this tick's draw
                    if (animation.getFrame(f, bitmap, true) >= 0) {
                        frame = f;
                    }
                }
                invalidate();
            };
            Choreographer60FpsContent.getInstance().addFrameCallback(tick, 60);
        }

        private void finish() {
            done = true;
            alpha = 0f;
            invalidate();
            final Choreographer60FpsContent.FrameCallback t = tick;
            tick = null;
            post(() -> { // not from inside the clock's own dispatch loop
                Choreographer60FpsContent.getInstance().removeFrameCallback(t);
                final ViewGroup parent = (ViewGroup) getParent();
                if (parent != null) {
                    parent.removeView(this);
                }
                animation.recycle();
                bitmap.recycle();
            });
            PromoDemoScript.log(PromoDemoScript.obj("event", "ai burst done", "lastFrame", frame));
        }

        @Override
        protected void onDraw(Canvas canvas) {
            if (done || frame < 0 || button == null || !button.isAttachedToWindow()) {
                return;
            }
            button.getLocationInWindow(at);
            getLocationInWindow(own);
            final float cx = at[0] - own[0] + button.getWidth() * button.getScaleX() / 2f + dx;
            final float cy = at[1] - own[1] + button.getHeight() * button.getScaleY() / 2f + dy;
            canvas.save();
            canvas.translate(cx, cy);
            if (mirror) {
                canvas.scale(-1f, 1f); // the button is at the field's left: the burst opens to the right (the app mirrors effects so too)
            }
            canvas.translate(-anchorX * size, -anchorY * size);
            dst.set(0, 0, size, size);
            paint.setAlpha((int) (255 * alpha));
            canvas.drawBitmap(bitmap, null, dst, paint);
            canvas.restore();
        }

    }
}

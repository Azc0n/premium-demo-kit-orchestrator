package org.telegram.messenger.promodemo;

import android.app.Instrumentation;
import android.os.HandlerThread;
import android.os.Handler;
import android.os.SystemClock;
import android.util.Log;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.DialogsActivity;
import org.telegram.ui.LaunchActivity;
import org.telegram.ui.Stories.StoryViewer;

import java.util.List;

/**
 * Plays a scenario of the profile's "autopilot" section inside the app: swipes are synthesized touch
 * events (120 Hz, Material 3 easing) injected through {@link Instrumentation#sendPointerSync}, which
 * reaches whichever of the app's own windows is on top (the chat list or the story viewer window).
 * Started by the "scenario" broadcast command; logs "scenario <name> finished" when the "end" step runs.
 */
public final class PromoDemoAutopilot {

    private static final String TAG = PromoDemo.TAG;
    private static final long SAMPLE_MS = 8; // ~120 Hz touch sampling

    private static HandlerThread thread;
    private static Handler handler;
    private static final Instrumentation instrumentation = new Instrumentation();
    private static boolean useDispatchFallback;

    private PromoDemoAutopilot() {}

    public static synchronized void start(String name) {
        PromoDemoProfile profile = PromoDemo.getProfile();
        List<PromoDemoProfile.Step> steps = profile != null && name != null ? profile.scenarios.get(name) : null;
        if (steps == null) {
            Log.e(TAG, "scenario not found: " + name);
            return;
        }
        if (thread == null) {
            thread = new HandlerThread("promo-demo-autopilot");
            thread.start();
            handler = new Handler(thread.getLooper());
        }
        handler.removeCallbacksAndMessages(null);
        handler.post(() -> run(name, steps));
    }

    public static synchronized void swipeCommand(String from, String to, int durationMs, String easing, int holdMs) {
        if (thread == null) {
            thread = new HandlerThread("promo-demo-autopilot");
            thread.start();
            handler = new Handler(thread.getLooper());
        }
        handler.post(() -> {
            try {
                View root = LaunchActivity.instance != null ? LaunchActivity.instance.getWindow().getDecorView() : null;
                int width = root != null ? root.getWidth() : AndroidUtilities.displaySize.x;
                int height = root != null ? root.getHeight() : AndroidUtilities.displaySize.y;
                String[] f = from.split(","), t = to.split(",");
                swipe(Float.parseFloat(f[0]) * width, Float.parseFloat(f[1]) * height, Float.parseFloat(t[0]) * width, Float.parseFloat(t[1]) * height, durationMs, easing, holdMs);
                Log.i(TAG, "swipe done");
            } catch (RuntimeException e) {
                Log.e(TAG, "swipe: bad arguments from=" + from + " to=" + to, e);
            }
        });
    }

    public static synchronized void tapCommand(String at, int durationMs) {
        if (thread == null) {
            thread = new HandlerThread("promo-demo-autopilot");
            thread.start();
            handler = new Handler(thread.getLooper());
        }
        handler.post(() -> {
            View root = LaunchActivity.instance != null ? LaunchActivity.instance.getWindow().getDecorView() : null;
            int width = root != null ? root.getWidth() : AndroidUtilities.displaySize.x;
            int height = root != null ? root.getHeight() : AndroidUtilities.displaySize.y;
            final float x, y;
            try {
                String[] a = at.split(",");
                x = Float.parseFloat(a[0]) * width;
                y = Float.parseFloat(a[1]) * height;
            } catch (RuntimeException e) {
                Log.e(TAG, "tap: bad argument at=" + at, e);
                return;
            }
            final long down = SystemClock.uptimeMillis();
            inject(MotionEvent.ACTION_DOWN, down, down, x, y);
            SystemClock.sleep(Math.max(durationMs, 1));
            inject(MotionEvent.ACTION_UP, down, SystemClock.uptimeMillis(), x, y);
            Log.i(TAG, "tap done at " + x + "," + y + " target=" + (topWindowView() == null ? "null" : topWindowView().getClass().getSimpleName()));
        });
    }

    private static void run(String name, List<PromoDemoProfile.Step> steps) {
        Log.i(TAG, "scenario " + name + " started");
        final long t0 = SystemClock.uptimeMillis();
        View root = LaunchActivity.instance != null ? LaunchActivity.instance.getWindow().getDecorView() : null;
        int width = root != null ? root.getWidth() : AndroidUtilities.displaySize.x;
        int height = root != null ? root.getHeight() : AndroidUtilities.displaySize.y;
        final float ts = PromoDemo.timeScale();
        for (PromoDemoProfile.Step step : steps) {
            sleepUntil(t0 + (long) (step.at * ts));
            Log.i(TAG, "step " + step.type + (step.cmd != null ? " " + step.cmd : "") + " at +" + (SystemClock.uptimeMillis() - t0) + "ms (profile " + step.at + "ms x" + ts + ")");
            switch (step.type) {
                case "swipe":
                    swipe(step.from[0] * width, step.from[1] * height, step.to[0] * width, step.to[1] * height,
                            (int) (step.durationMs * ts), step.easing, (int) (step.holdMs * ts));
                    break;
                case "tap":
                case "press": { // tap: finger-down time stays real time (GestureDetector's tap timeout is not scaled); press: held durationMs of the clip
                    float x = step.from[0] * width, y = step.from[1] * height;
                    View window = null;
                    if (step.target != null) {
                        final Point p = resolve(step.target);
                        if (p == null) {
                            Log.e(TAG, step.type + " target not found: " + step.target);
                            break;
                        }
                        x = p.x;
                        y = p.y;
                        window = p.root;
                    }
                    final long down = SystemClock.uptimeMillis();
                    inject(MotionEvent.ACTION_DOWN, down, down, x, y, window);
                    if ("press".equals(step.type)) {
                        sleepUntil(down + (long) (step.durationMs * ts));
                    } else {
                        SystemClock.sleep(Math.max(step.durationMs, 1));
                    }
                    inject(MotionEvent.ACTION_UP, down, SystemClock.uptimeMillis(), x, y, window);
                    Log.i(TAG, step.type + " " + (step.target != null ? step.target + " " : "") + "at " + (int) x + "," + (int) y);
                    break;
                }
                case "drag": { // from a named point (or the from fraction) by byDp, or until anchor reaches toTarget; the easing curve, no slop step
                    float x = step.from[0] * width, y = step.from[1] * height;
                    if (step.target != null) {
                        final Point p = resolve(step.target);
                        if (p == null) {
                            Log.e(TAG, "drag target not found: " + step.target);
                            break;
                        }
                        x = p.x;
                        y = p.y;
                    }
                    float dx = step.byDp != null ? AndroidUtilities.dpf2(step.byDp[0]) : (step.to[0] - step.from[0]) * width;
                    float dy = step.byDp != null ? AndroidUtilities.dpf2(step.byDp[1]) : (step.to[1] - step.from[1]) * height;
                    if (step.toTarget != null) {
                        final Point to = resolve(step.toTarget);
                        final Point anchor = step.anchor != null ? resolve(step.anchor) : new Point(x, y, null);
                        if (to == null || anchor == null) {
                            Log.e(TAG, "drag points not found: " + step.toTarget + " / " + step.anchor);
                            break;
                        }
                        dx = to.x - anchor.x;
                        dy = to.y - anchor.y;
                    }
                    drag(x, y, x + dx, y + dy, (int) (step.durationMs * ts), step.easing, (int) (step.holdMs * ts));
                    Log.i(TAG, "drag " + (step.target != null ? step.target + " " : "") + "from " + (int) x + "," + (int) y + " by " + (int) dx + "," + (int) dy);
                    break;
                }
                case "type":
                    PromoDemoQuote.type(step.text, step.staggerMs);
                    break;
                case "command":
                    runCommand(step.cmd, step.variant);
                    break;
                case "end":
                    Log.i(TAG, "scenario " + name + " finished");
                    return;
                default:
                    break;
            }
        }
        Log.i(TAG, "scenario " + name + " finished");
    }

    private static void runCommand(String cmd, int variant) {
        if (cmd == null) {
            return;
        }
        AndroidUtilities.runOnUIThread(() -> {
            BaseFragment f = LaunchActivity.getLastFragmentIncludeMainTabs();
            StoryViewer viewer = f != null ? f.getLastStoryViewer() : null;
            switch (cmd) {
                case "reset":
                    if (viewer != null && viewer.isShown()) {
                        viewer.close(false);
                    }
                    if (f instanceof DialogsActivity) {
                        ((DialogsActivity) f).promoDemoResetToLaunchState(variant);
                    }
                    break;
                case "closeStory":
                    if (viewer != null && viewer.isShown()) {
                        viewer.close(false);
                    }
                    break;
                case "advance": // the viewer's own tap handler, called directly: deterministic timing
                    if (viewer != null && viewer.isShown()) {
                        viewer.switchByTap(true);
                    }
                    break;
                case "prepare":
                    if (f instanceof DialogsActivity) {
                        ((DialogsActivity) f).promoDemoPrepare();
                    }
                    break;
                case "settingsTab": // the main tabs' third tab (Settings), at once
                    selectSettingsTab();
                    break;
                case "geometry": // the article's frame on screen, logged (equal at both ends of the loop)
                    PromoDemoQuote.logGeometry(variant == 0 ? "t0" : "end");
                    break;
                case "clearSelection": // the text and the message selection end (warm-up)
                    if (PromoDemoQuote.chat() != null) {
                        PromoDemoQuote.chat().promoDemoClearSelection();
                    }
                    break;
            }
        });
    }

    static void selectSettingsTab() {
        final BaseFragment last = LaunchActivity.getLastFragment();
        if (last instanceof org.telegram.ui.MainTabsActivity) {
            final org.telegram.ui.MainTabsActivity tabs = (org.telegram.ui.MainTabsActivity) last;
            if (tabs.tabs != null && tabs.tabs.length > 2) {
                tabs.tabs[2].performClick(); // the tab's own click: indicator and page
            }
        }
    }

    // ---------------------------------------------------------------- named points

    /** A point in a window's coordinates; root = that window's root view (null: the activity's). */
    static final class Point {
        final float x, y;
        final View root;

        Point(float x, float y, View root) {
            this.x = x;
            this.y = y;
            this.root = root;
        }
    }

    /** A named point, looked up on the UI thread when the step runs. */
    static Point resolve(String target) {
        final Point[] out = new Point[1];
        final java.util.concurrent.CountDownLatch done = new java.util.concurrent.CountDownLatch(1);
        AndroidUtilities.runOnUIThread(() -> {
            try {
                out[0] = resolveOnUi(target);
            } catch (Throwable e) {
                Log.e(TAG, "resolve " + target, e);
            } finally {
                done.countDown();
            }
        });
        try {
            done.await(2, java.util.concurrent.TimeUnit.SECONDS);
        } catch (InterruptedException ignore) {
        }
        return out[0];
    }

    /**
     * quote.start  the middle of the first word of the profile's quote in the article on screen
     * quote.end    just past the quote's last character
     * selection.endHandle / selection.end  the selection's end handle (to hold) / its end in the text
     * toolbar.quote  the selection toolbar's Quote (in the toolbar's own window)
     * composer.send  the composer's send button (its circle)
     * reply.header   the reply header of the newest outgoing message
     */
    private static Point resolveOnUi(String target) {
        final org.telegram.ui.ChatActivity chat = PromoDemoQuote.chat();
        if (chat == null) {
            return PromoDemoTargets.resolveOnUi(target); // the schema's families (chatList.*, nav.*, ...)
        }
        switch (target) {
            case "quote.start":
            case "quote.end":
                return quotePoint(chat, target.endsWith("end"));
            case "selection.endHandle":
            case "selection.end": {
                final float[] p = chat.promoDemoTextSelection() != null ? chat.promoDemoTextSelection().promoDemoEndPoints() : null;
                if (p == null) {
                    return null;
                }
                return target.endsWith("Handle") ? new Point(p[0], p[1], null) : new Point(p[2], p[3], null);
            }
            case "toolbar.quote": {
                final View item = chat.promoDemoTextSelection() != null ? chat.promoDemoTextSelection().promoDemoActionItem(org.telegram.messenger.R.id.menu_quote) : null;
                final float[] c = centerInWindow(item);
                return c != null ? new Point(c[0], c[1], item.getRootView()) : null;
            }
            case "composer.send": {
                // the round button at the view's right end (the view is wider; a tap left of the circle does nothing)
                final View send = chat.getChatActivityEnterView() != null ? chat.getChatActivityEnterView().getSendButton() : null;
                final float[] c = centerInWindow(send);
                return c != null ? new Point(c[0] + send.getWidth() / 2f - send.getHeight() / 2f, c[1], null) : null;
            }
            case "reply.header": {
                for (int i = 0; i < chat.getChatListView().getChildCount(); i++) {
                    final View child = chat.getChatListView().getChildAt(i);
                    if (child instanceof org.telegram.ui.Cells.ChatMessageCell) {
                        final org.telegram.ui.Cells.ChatMessageCell cell = (org.telegram.ui.Cells.ChatMessageCell) child;
                        final org.telegram.messenger.MessageObject m = cell.getMessageObject();
                        if (m != null && m.isOutOwner() && m.replyMessageObject != null && cell.replyHeight > 0) {
                            final int[] loc = new int[2];
                            cell.getLocationInWindow(loc);
                            return new Point(loc[0] + cell.replyStartX + AndroidUtilities.dp(48), loc[1] + cell.replyStartY + cell.replyHeight / 2f, null);
                        }
                    }
                }
                return null;
            }
        }
        return PromoDemoTargets.resolveOnUi(target); // the schema's families (chat.message[n], composer.*, ...)
    }

    /** A point of the profile's quote in the article on screen: its first word's middle, or just past its end. */
    private static Point quotePoint(org.telegram.ui.ChatActivity chat, boolean end) {
        final org.telegram.messenger.MessageObject article = PromoDemoQuote.article(chat);
        final org.telegram.ui.Cells.ChatMessageCell cell = PromoDemoQuote.cellOf(chat, article);
        final String quote = PromoDemoQuote.quoteText();
        final int[] range = cell != null && quote != null ? org.telegram.messenger.RichQuote.findQuote(article, quote, -1) : null;
        if (range == null) {
            return null;
        }
        final org.telegram.messenger.RichMessageLayout rich = article.richLayout;
        final float[] a, b;
        if (end) {
            a = b = textPoint(rich, range[1], true);
        } else {
            int wordEnd = range[0];
            final CharSequence joined = rich.joinedText;
            while (wordEnd < range[1] && !Character.isWhitespace(joined.charAt(wordEnd))) {
                wordEnd++;
            }
            a = textPoint(rich, range[0], false);
            b = textPoint(rich, wordEnd, true);
        }
        if (a == null || b == null) {
            return null;
        }
        final int[] loc = new int[2];
        cell.getLocationInWindow(loc);
        final float x = end ? a[0] + AndroidUtilities.dp(3) : (a[0] + b[0]) / 2f;
        return new Point(loc[0] + cell.textX + x, loc[1] + cell.textY + a[1], null);
    }

    /** {x, middle of the line} of a joinedText offset, relative to the rich layout's origin. */
    private static float[] textPoint(org.telegram.messenger.RichMessageLayout rich, int offset, boolean endOfRun) {
        for (int i = rich.textBlocks.size() - 1; i >= 0; i--) {
            final int blockStart = rich.textBlockCharOffsets.get(i);
            if (offset < blockStart || endOfRun && offset == blockStart && i > 0) {
                continue;
            }
            final org.telegram.ui.Cells.TextSelectionHelper.TextLayoutBlock block = rich.textBlocks.get(i);
            final android.text.Layout layout = block.getLayout();
            if (layout == null) {
                return null;
            }
            final int local = Math.min(offset - blockStart, layout.getText().length());
            final int line = layout.getLineForOffset(endOfRun && local > 0 ? local - 1 : local);
            final float x = endOfRun && local > 0 && local >= layout.getLineEnd(line) ? layout.getLineRight(line) : layout.getPrimaryHorizontal(local);
            return new float[]{block.getX() + x, block.getY() + (layout.getLineTop(line) + layout.getLineBottom(line)) / 2f};
        }
        return null;
    }

    private static float[] centerInWindow(View v) {
        // shown with its bounds (isLaidOut() is false again after a re-attach until the next layout pass, though the
        // view is on screen)
        if (v == null || !v.isShown() || v.getWidth() == 0 || v.getHeight() == 0) {
            return null;
        }
        final int[] loc = new int[2];
        v.getLocationInWindow(loc);
        return new float[]{loc[0] + v.getWidth() / 2f, loc[1] + v.getHeight() / 2f};
    }

    /** A finger drag without the stories' slop step: down, the eased path, an optional rest, up. */
    private static void drag(float x1, float y1, float x2, float y2, int durationMs, String easing, int holdMs) {
        final long down = SystemClock.uptimeMillis();
        inject(MotionEvent.ACTION_DOWN, down, down, x1, y1);
        long t;
        while ((t = SystemClock.uptimeMillis()) - down < durationMs) {
            final float p = ease(easing, (t - down) / (float) durationMs);
            inject(MotionEvent.ACTION_MOVE, down, t, x1 + (x2 - x1) * p, y1 + (y2 - y1) * p);
            SystemClock.sleep(SAMPLE_MS);
        }
        final long end = SystemClock.uptimeMillis();
        inject(MotionEvent.ACTION_MOVE, down, end, x2, y2);
        while ((t = SystemClock.uptimeMillis()) - end < holdMs) {
            inject(MotionEvent.ACTION_MOVE, down, t, x2, y2);
            SystemClock.sleep(SAMPLE_MS);
        }
        inject(MotionEvent.ACTION_UP, down, SystemClock.uptimeMillis(), x2, y2);
    }

    private static void sleepUntil(long uptime) {
        long d;
        while ((d = uptime - SystemClock.uptimeMillis()) > 0) {
            SystemClock.sleep(Math.min(d, 4));
        }
    }

    private static void swipe(float x1, float y1, float x2, float y2, int durationMs, String easing, int holdMs) {
        final long down = SystemClock.uptimeMillis();
        inject(MotionEvent.ACTION_DOWN, down, down, x1, y1);
        // cross the touch slop right away (a real swipe does within the first sample) so the pager, not
        // the page underneath, owns the gesture from the start; the rest follows the easing curve
        float len = (float) Math.hypot(x2 - x1, y2 - y1);
        float slopP = len > 0 ? Math.min(0.08f, AndroidUtilities.dp(10) / len) : 0f;
        inject(MotionEvent.ACTION_MOVE, down, down + 1, x1 + (x2 - x1) * slopP, y1 + (y2 - y1) * slopP);
        long t;
        float lastP = slopP;
        // the M3 emphasized curve has a near-vertical stretch (~20% of the path in ~3% of the time); a
        // single touch event jumping that far confuses the story pager, so big steps are split into
        // intermediate MOVE events (same timestamp, same curve)
        final float maxStep = 0.04f;
        while ((t = SystemClock.uptimeMillis()) - down < durationMs) {
            float p = slopP + (1f - slopP) * ease(easing, (t - down) / (float) durationMs);
            if (p - lastP > maxStep) {
                int n = (int) Math.ceil((p - lastP) / maxStep);
                for (int i = 1; i < n; i++) {
                    float q = lastP + (p - lastP) * i / n;
                    inject(MotionEvent.ACTION_MOVE, down, t, x1 + (x2 - x1) * q, y1 + (y2 - y1) * q);
                }
            }
            inject(MotionEvent.ACTION_MOVE, down, t, x1 + (x2 - x1) * p, y1 + (y2 - y1) * p);
            lastP = p;
            SystemClock.sleep(SAMPLE_MS);
        }
        long end = SystemClock.uptimeMillis();
        inject(MotionEvent.ACTION_MOVE, down, end, x2, y2);
        while ((t = SystemClock.uptimeMillis()) - end < holdMs) { // finger rests at the end point before lifting
            inject(MotionEvent.ACTION_MOVE, down, t, x2, y2);
            SystemClock.sleep(SAMPLE_MS);
        }
        inject(MotionEvent.ACTION_UP, down, SystemClock.uptimeMillis(), x2, y2);
    }

    private static void inject(int action, long downTime, long eventTime, float x, float y) {
        inject(action, downTime, eventTime, x, y, null);
    }

    /** root: the window's root view the point belongs to (a popup's), null = the activity's or the story viewer's. */
    static void inject(int action, long downTime, long eventTime, float x, float y, View root) {
        MotionEvent ev = MotionEvent.obtain(downTime, eventTime, action, x, y, 0);
        ev.setSource(InputDevice.SOURCE_TOUCHSCREEN);
        if (root != null) {
            final MotionEvent copy = MotionEvent.obtain(ev);
            ev.recycle();
            AndroidUtilities.runOnUIThread(() -> {
                root.dispatchTouchEvent(copy);
                copy.recycle();
            });
            return;
        }
        try {
            if (!useDispatchFallback) {
                instrumentation.sendPointerSync(ev);
                return;
            }
        } catch (SecurityException e) {
            Log.w(TAG, "sendPointerSync refused, dispatching to the top window directly", e);
            useDispatchFallback = true;
        }
        final MotionEvent copy = MotionEvent.obtain(ev);
        ev.recycle();
        AndroidUtilities.runOnUIThread(() -> {
            View target = topWindowView();
            if (target != null) {
                target.dispatchTouchEvent(copy);
            }
            copy.recycle();
        });
    }

    private static View topWindowView() {
        BaseFragment f = LaunchActivity.getLastFragmentIncludeMainTabs();
        StoryViewer viewer = f != null ? f.getLastStoryViewer() : null;
        if (viewer != null && viewer.isShown() && viewer.windowView != null) {
            return viewer.windowView;
        }
        return LaunchActivity.instance != null ? LaunchActivity.instance.getWindow().getDecorView() : null;
    }

    // ---------------------------------------------------------------- easing (Material 3)

    static float ease(String name, float t) {
        t = Math.max(0f, Math.min(1f, t));
        if (name == null) {
            name = "emphasized";
        }
        if (name.startsWith("release")) {
            // ease in, leave with a speed: p(0) = 0, p(1) = 1, p'(0) = 0, p'(1) = slope (in units of the mean speed),
            // a finger that lets go while still moving (a Hermite cubic; "release:0.6")
            final float m = name.indexOf(':') > 0 ? Float.parseFloat(name.substring(name.indexOf(':') + 1)) : 0.6f;
            return (m - 2f) * t * t * t + (3f - m) * t * t;
        }
        switch (name) {
            case "linear":
                return t;
            case "spring": {
                // a critically damped spring (stiffness 400, damping 40, mass 1: omega 20/s) over a 0.5 s path, as a
                // flick settles; normalised to end exactly at 1
                final double w = 20.0, d = 0.5, x = t * d;
                final double end = 1.0 - (1.0 + w * d) * Math.exp(-w * d);
                return (float) ((1.0 - (1.0 + w * x) * Math.exp(-w * x)) / end);
            }
            case "easeInOutQuad":
                return t < 0.5f ? 2f * t * t : 1f - (float) Math.pow(-2f * t + 2f, 2) / 2f;
            case "standard":            // cubic-bezier(0.2, 0, 0, 1)
                return cubicBezier(0.2f, 0f, 0f, 1f, t);
            case "emphasizedDecelerate": // cubic-bezier(0.05, 0.7, 0.1, 1)
                return cubicBezier(0.05f, 0.7f, 0.1f, 1f, t);
            case "emphasizedAccelerate": // cubic-bezier(0.3, 0, 0.8, 0.15)
                return cubicBezier(0.3f, 0f, 0.8f, 0.15f, t);
            case "emphasized":
            default:
                // M3 emphasized: two cubic segments
                // M 0,0 C 0.05,0 0.133333,0.06 0.166666,0.4 C 0.208333,0.82 0.25,1 1,1
                if (t < 0.166666f) {
                    return bezierSegment(0f, 0f, 0.05f, 0f, 0.133333f, 0.06f, 0.166666f, 0.4f, t);
                }
                return bezierSegment(0.166666f, 0.4f, 0.208333f, 0.82f, 0.25f, 1f, 1f, 1f, t);
        }
    }

    /** y for the given x on a CSS-style cubic bezier (0,0)-(x1,y1)-(x2,y2)-(1,1). */
    private static float cubicBezier(float x1, float y1, float x2, float y2, float x) {
        return bezierSegment(0f, 0f, x1, y1, x2, y2, 1f, 1f, x);
    }

    private static float bezierSegment(float x0, float y0, float x1, float y1, float x2, float y2, float x3, float y3, float x) {
        float lo = 0f, hi = 1f, s = 0.5f;
        for (int i = 0; i < 24; i++) {
            s = (lo + hi) / 2f;
            float bx = bez(x0, x1, x2, x3, s);
            if (bx < x) {
                lo = s;
            } else {
                hi = s;
            }
        }
        return bez(y0, y1, y2, y3, s);
    }

    private static float bez(float p0, float p1, float p2, float p3, float s) {
        float u = 1f - s;
        return u * u * u * p0 + 3f * u * u * s * p1 + 3f * u * s * s * p2 + s * s * s * p3;
    }
}

package org.telegram.messenger.promodemo;

import android.animation.ValueAnimator;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.os.SystemClock;
import android.util.Log;
import android.view.Choreographer;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.ui.LaunchActivity;

import java.util.ArrayList;
import java.util.List;

/**
 * The script's "effect" registry: demo-only overlays the old clips did in post. Each effect is documented in the
 * clip's plan; an unknown name fails the take. Times: {@code untilUptime} is the device uptime (already in real
 * time) at which the effect ends, -1 = it stays. The folder_tags effects run on the demo time scale: their
 * durations are clip seconds, evaluated against the real clock divided by {@link PromoDemo#timeScale()}, so a
 * slow-motion take sped up shows them frame-exact; a beat's {@code t} is the last unchanged frame.
 * <ul>
 *   <li>{@code dimHighlight}: everything but a window around a target is dimmed. params: {@code target} (a target
 *   name) or {@code rect} [x, y, w, h] in dp, {@code w}/{@code h} (dp, the window around the target point, default
 *   300 x 56), {@code radius} (dp, default 12), {@code alpha} (0..1, default 0.5), {@code fade} (clip seconds,
 *   default 0.25).</li>
 *   <li>{@code dim} (folder_tags): the whole screen blended towards {@code colour} (default white) until the content
 *   keeps {@code to} of its strength (0.3), over {@code duration} clip seconds with an ease-in-out, except the holes
 *   of the {@code keep} list ({@link PromoDemoFolderTags#holes}: the status bar, inactive folder-tab labels, tag
 *   pills; label/pill holes sized for {@code labelScale}/{@code pillScale}). A second {@code dim} beat with
 *   {@code to: 1} fades the same overlay out and removes it. The holes are logged as {@code {"event":"effect"}}.</li>
 *   <li>{@code spotlight} (folder_tags): the folder named by {@code folderIndex} (tab index) or {@code folder}
 *   (name) is highlighted: its tab label grows to {@code labelScale} (1.15) about its centre and takes the folder's
 *   colour ({@code colour}: "folder" or "#RRGGBB"), the pills of that folder grow to {@code pillScale} (1.05), over
 *   {@code in} clip seconds, held {@code hold}, back over {@code out} (ease-in-out both ways). The label and pill
 *   rects it drives are logged.</li>
 * </ul>
 */
public final class PromoDemoEffects {

    private static final String TAG = PromoDemo.TAG;

    private PromoDemoEffects() {}

    /** Called on the script thread. */
    static void start(String name, JSONObject params, long untilUptime) {
        if (name == null) {
            throw new PromoDemoTargets.NotFound("effect needs a name");
        }
        switch (name) {
            case "dimHighlight":
                dimHighlight(params != null ? params : new JSONObject(), untilUptime);
                break;
            case "dim":
                dim(params != null ? params : new JSONObject());
                break;
            case "spotlight":
                spotlight(params != null ? params : new JSONObject());
                break;
            case "cardPop":
                cardPop(params != null ? params : new JSONObject());
                break;
            case "bubbleZoom":
                bubbleZoom(params != null ? params : new JSONObject());
                break;
            case "pillZoom":
                pillZoom(params != null ? params : new JSONObject());
                break;
            case "sizePulse":
                sizePulse(params != null ? params : new JSONObject());
                break;
            default:
                throw new PromoDemoTargets.NotFound("unknown effect '" + name + "' (registry: dimHighlight, dim, spotlight, cardPop, bubbleZoom, pillZoom, sizePulse)");
        }
    }

    /**
     * business_intro: the empty chat's intro card grows to `scale` over `up` s, holds `hold` s and shrinks back over
     * `down` s (ease in-out, about its centre; durations are device-animator scaled = clip seconds).
     */
    /**
     * faster_download: the old clip's bubble zoom — the chat's message {@code message} (n-th from the bottom) scales to
     * {@code scale} about its bubble's leading edge (vertical centre) over {@code duration} (device-animator scaled =
     * clip seconds), raised above its neighbours with a soft shadow of the bubble's shape while above 1; a second beat
     * with scale 1 brings it back.
     */
    private static void bubbleZoom(JSONObject params) {
        final int n = params.optInt("message", -1);
        final float scale = (float) params.optDouble("scale", 1.27);
        final long ms = (long) (params.optDouble("duration", 0.27) * 1000);
        PromoDemoScript.ui(() -> {
            final org.telegram.ui.ChatActivity c = PromoDemoTargets.chat();
            if (c == null) {
                throw new PromoDemoTargets.NotFound("bubbleZoom: no chat on screen");
            }
            final org.telegram.ui.Cells.ChatMessageCell cell = PromoDemoScript.anyCellOf(c, PromoDemoTargets.message(c, n, null, "bubbleZoom message[" + n + "]"));
            if (cell == null) {
                throw new PromoDemoTargets.NotFound("bubbleZoom: message[" + n + "] is not laid out");
            }
            final int left = cell.getBackgroundDrawableLeft(), right = cell.getBackgroundDrawableRight();
            final int top = cell.getBackgroundDrawableTop(), bottom = cell.getBackgroundDrawableBottom();
            cell.setPivotX(left);
            cell.setPivotY((top + bottom) / 2f);
            final boolean up = scale > 1.001f;
            if (up) {
                final float radius = AndroidUtilities.dp(16);
                cell.setOutlineProvider(new android.view.ViewOutlineProvider() {
                    @Override
                    public void getOutline(View view, android.graphics.Outline outline) {
                        outline.setRoundRect(left, top, right, bottom, radius);
                    }
                });
                cell.setClipToOutline(false);
            }
            cell.animate().cancel();
            cell.animate().scaleX(scale).scaleY(scale).translationZ(up ? AndroidUtilities.dp(10) : 0).setDuration(ms)
                    .setInterpolator(up ? org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT : org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH)
                    .withEndAction(() -> {
                        if (!up) {
                            cell.setOutlineProvider(android.view.ViewOutlineProvider.BACKGROUND);
                        }
                    }).start();
            PromoDemoScript.log(PromoDemoScript.obj("event", "bubbleZoom", "message", n, "scale", scale, "bubble", "[" + left + "," + top + "," + right + "," + bottom + "]"));
            return null;
        });
    }

    /**
     * more_upload: the video's duration / size pill of message {@code message} zoomed to {@code scale} about its top-left
     * corner over {@code in}, held {@code hold}, back over {@code out} (device-animator scaled = clip seconds).
     */
    private static void pillZoom(JSONObject params) {
        final int n = params.optInt("message", 0);
        final float scale = (float) params.optDouble("scale", 2.0);
        final long in = (long) (params.optDouble("in", 0.45) * 1000), hold = (long) (params.optDouble("hold", 0.4) * 1000), out = (long) (params.optDouble("out", 0.23) * 1000);
        PromoDemoScript.ui(() -> {
            final org.telegram.ui.ChatActivity c = PromoDemoTargets.chat();
            final org.telegram.ui.Cells.ChatMessageCell cell = c != null ? PromoDemoScript.anyCellOf(c, PromoDemoTargets.message(c, n, null, "pillZoom message[" + n + "]")) : null;
            if (cell == null) {
                throw new PromoDemoTargets.NotFound("pillZoom: message[" + n + "] is not laid out");
            }
            final android.animation.ValueAnimator up = android.animation.ValueAnimator.ofFloat(1f, scale);
            up.setDuration(in);
            up.setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT);
            final android.animation.ValueAnimator down = android.animation.ValueAnimator.ofFloat(scale, 1f);
            down.setDuration(out);
            down.setStartDelay(hold);
            down.setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH);
            final android.animation.ValueAnimator.AnimatorUpdateListener l = a -> {
                cell.promoDemoPillScale = (float) a.getAnimatedValue();
                cell.invalidate();
            };
            up.addUpdateListener(l);
            down.addUpdateListener(l);
            final android.animation.AnimatorSet set = new android.animation.AnimatorSet();
            set.playSequentially(up, down);
            set.start();
            return null;
        });
    }

    /**
     * more_upload: the attach sheet's size label {@code label} (e.g. "4.00 GB") pulses: it grows to {@code scale} about
     * its left edge in a bold purple over {@code in}, holds {@code hold}, back over {@code out}.
     */
    private static void sizePulse(JSONObject params) {
        final String label = params.optString("label", "");
        final float scale = (float) params.optDouble("scale", 2.0);
        final long in = (long) (params.optDouble("in", 0.2) * 1000), hold = (long) (params.optDouble("hold", 0.4) * 1000), out = (long) (params.optDouble("out", 0.25) * 1000);
        PromoDemoScript.ui(() -> {
            android.widget.TextView found = null;
            for (View root : PromoDemoWindows.roots()) {
                final java.util.List<View> views = new java.util.ArrayList<>();
                PromoDemoTargets.collect(root, views, v -> v instanceof android.widget.TextView && v.isShown() && ((android.widget.TextView) v).getText() != null && ((android.widget.TextView) v).getText().toString().startsWith(label));
                if (!views.isEmpty()) {
                    found = (android.widget.TextView) views.get(0);
                    break;
                }
            }
            if (found == null) {
                throw new PromoDemoTargets.NotFound("sizePulse: no '" + label + "' on screen");
            }
            final android.widget.TextView tv = found;
            final int colour = tv.getCurrentTextColor();
            tv.setPivotX(0);
            tv.setPivotY(tv.getHeight() / 2f);
            tv.setTextColor(0xff7b61ff);
            tv.setTypeface(AndroidUtilities.bold());
            tv.animate().scaleX(scale).scaleY(scale).setDuration(in).setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT)
                    .withEndAction(() -> tv.animate().scaleX(1f).scaleY(1f).setStartDelay(hold).setDuration(out).setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH)
                            .withEndAction(() -> {
                                tv.setTextColor(colour);
                                tv.setTypeface(null);
                            }).start()).start();
            return null;
        });
    }

    private static void cardPop(JSONObject params) {
        final float scale = (float) params.optDouble("scale", 1.115);
        final long up = (long) (params.optDouble("up", 0.283) * 1000);
        final long hold = (long) (params.optDouble("hold", 0.217) * 1000);
        final long down = (long) (params.optDouble("down", 0.283) * 1000);
        PromoDemoScript.ui(() -> {
            final org.telegram.ui.ChatActivity c = PromoDemoTargets.chat();
            final View card = c != null ? c.promoDemoGreetingsView() : null;
            if (card == null) {
                throw new PromoDemoTargets.NotFound("cardPop: no intro card on screen");
            }
            card.setPivotX(card.getWidth() / 2f);
            card.setPivotY(card.getHeight() / 2f);
            // the card's parents clip it to its own size: the pop grew only sideways and its rounded corners were cut
            // square (stage-1 review of business_intro, DECISIONS 37) — unclipped while it pops, as it was after
            final java.util.ArrayList<ViewGroup> unclipped = new java.util.ArrayList<>();
            final java.util.ArrayList<boolean[]> was = new java.util.ArrayList<>();
            final View fragmentView = c.getFragmentView();
            android.view.ViewParent parent = card.getParent();
            while (parent instanceof ViewGroup) {
                final ViewGroup g = (ViewGroup) parent;
                unclipped.add(g);
                was.add(new boolean[]{g.getClipChildren(), g.getClipToPadding()});
                g.setClipChildren(false);
                g.setClipToPadding(false);
                if (g == fragmentView) {
                    break;
                }
                parent = g.getParent();
            }
            final android.animation.AnimatorSet grow = new android.animation.AnimatorSet();
            grow.playTogether(android.animation.ObjectAnimator.ofFloat(card, View.SCALE_X, 1f, scale), android.animation.ObjectAnimator.ofFloat(card, View.SCALE_Y, 1f, scale));
            grow.setDuration(up);
            final android.animation.AnimatorSet shrink = new android.animation.AnimatorSet();
            shrink.playTogether(android.animation.ObjectAnimator.ofFloat(card, View.SCALE_X, scale, 1f), android.animation.ObjectAnimator.ofFloat(card, View.SCALE_Y, scale, 1f));
            shrink.setDuration(down);
            shrink.setStartDelay(hold);
            final android.animation.AnimatorSet pop = new android.animation.AnimatorSet();
            pop.playSequentially(grow, shrink);
            pop.setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH);
            // V4: diagonal glossy specular shimmer sweeping across the business intro card during pop
            final int cw = Math.max(1, card.getWidth()), ch = Math.max(1, card.getHeight());
            final float[] sheenP = {0f};
            final android.graphics.drawable.Drawable sheen = new android.graphics.drawable.Drawable() {
                final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
                final Path clip = new Path();
                @Override
                public void draw(Canvas canvas) {
                    final float t = sheenP[0];
                    if (t <= 0f || t >= 1f) return;
                    final float alpha = (float) Math.sin(t * Math.PI) * 0.55f;
                    clip.reset();
                    clip.addRoundRect(0, 0, cw, ch, AndroidUtilities.dp(18), AndroidUtilities.dp(18), Path.Direction.CW);
                    canvas.save();
                    canvas.clipPath(clip);
                    final float span = cw + ch;
                    final float pos = -ch * 0.6f + t * (span + ch * 0.6f);
                    final float band = cw * 0.28f;
                    p.setShader(new android.graphics.LinearGradient(
                            pos - band, 0, pos + band, ch * 0.55f,
                            new int[]{0x00FFFFFF, Color.argb(Math.round(alpha * 255), 255, 255, 255), 0x00FFFFFF},
                            new float[]{0f, 0.5f, 1f}, android.graphics.Shader.TileMode.CLAMP));
                    canvas.drawRect(0, 0, cw, ch, p);
                    canvas.restore();
                }
                @Override public void setAlpha(int a) {}
                @Override public void setColorFilter(android.graphics.ColorFilter cf) {}
                @Override public int getOpacity() { return android.graphics.PixelFormat.TRANSLUCENT; }
            };
            sheen.setBounds(0, 0, cw, ch);
            card.getOverlay().add(sheen);
            final ValueAnimator sheenAnim = ValueAnimator.ofFloat(0f, 1f);
            sheenAnim.setDuration(up + hold + down);
            sheenAnim.setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_BOTH);
            sheenAnim.addUpdateListener(va -> {
                sheenP[0] = (float) va.getAnimatedValue();
                card.invalidate();
            });
            pop.addListener(new android.animation.AnimatorListenerAdapter() {
                @Override
                public void onAnimationEnd(android.animation.Animator animation) {
                    card.getOverlay().remove(sheen);
                    for (int i = 0; i < unclipped.size(); i++) {
                        unclipped.get(i).setClipChildren(was.get(i)[0]);
                        unclipped.get(i).setClipToPadding(was.get(i)[1]);
                    }
                }
            });
            pop.start();
            sheenAnim.start();
            return null;
        });
    }

    private static void dimHighlight(JSONObject params, long untilUptime) {
        final RectF hole = new RectF();
        final JSONArray rect = params.optJSONArray("rect");
        if (rect != null && rect.length() == 4) {
            final float x = AndroidUtilities.dpf2((float) rect.optDouble(0)), y = AndroidUtilities.dpf2((float) rect.optDouble(1));
            hole.set(x, y, x + AndroidUtilities.dpf2((float) rect.optDouble(2)), y + AndroidUtilities.dpf2((float) rect.optDouble(3)));
        } else {
            final String target = params.optString("target", null);
            if (target == null) {
                throw new PromoDemoTargets.NotFound("dimHighlight needs params.target or params.rect");
            }
            final PromoDemoAutopilot.Point p = PromoDemoScript.resolve(target);
            final float w = AndroidUtilities.dpf2((float) params.optDouble("w", 300)), h = AndroidUtilities.dpf2((float) params.optDouble("h", 56));
            hole.set(p.x - w / 2, p.y - h / 2, p.x + w / 2, p.y + h / 2);
        }
        final float radius = AndroidUtilities.dpf2((float) params.optDouble("radius", 12));
        final float alpha = (float) params.optDouble("alpha", 0.5);
        final long fadeMs = (long) (params.optDouble("fade", 0.25) * 1000); // the animator scale stretches it with the take
        final long now = SystemClock.uptimeMillis();
        final long stayMs = untilUptime > 0 ? Math.max(0, untilUptime - now) : -1;
        PromoDemoScript.ui(() -> {
            final ViewGroup decor = (ViewGroup) LaunchActivity.instance.getWindow().getDecorView();
            final DimView v = new DimView(decor.getContext(), hole, radius, alpha);
            v.setElevation(AndroidUtilities.dp(900));
            decor.addView(v, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
            v.fade(true, fadeMs, null);
            if (stayMs >= 0) {
                final long outAt = Math.max(0, stayMs - PromoDemo.scaledDuration(fadeMs));
                v.postDelayed(() -> v.fade(false, fadeMs, () -> decor.removeView(v)), outAt);
            }
            Log.i(TAG, "effect dimHighlight: hole " + hole + " for " + (stayMs < 0 ? "ever" : stayMs + " ms real"));
            return null;
        });
    }

    private static final class DimView extends View {
        private final RectF hole;
        private final float radius, maxAlpha;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path path = new Path();
        private float progress;

        DimView(android.content.Context context, RectF hole, float radius, float maxAlpha) {
            super(context);
            this.hole = hole;
            this.radius = radius;
            this.maxAlpha = maxAlpha;
            paint.setColor(Color.BLACK);
        }

        void fade(boolean in, long durationMs, Runnable end) {
            final ValueAnimator a = ValueAnimator.ofFloat(progress, in ? 1f : 0f);
            a.setDuration(durationMs);
            a.addUpdateListener(v -> {
                progress = (float) v.getAnimatedValue();
                invalidate();
            });
            if (end != null) {
                a.addListener(new android.animation.AnimatorListenerAdapter() {
                    @Override
                    public void onAnimationEnd(android.animation.Animator animation) {
                        end.run();
                    }
                });
            }
            a.start();
        }

        @Override
        protected void onDraw(Canvas canvas) {
            path.rewind();
            path.setFillType(Path.FillType.EVEN_ODD);
            path.addRect(0, 0, getWidth(), getHeight(), Path.Direction.CW);
            path.addRoundRect(hole, radius, radius, Path.Direction.CW);
            paint.setAlpha(Math.round(255 * maxAlpha * progress));
            canvas.drawPath(path, paint);
        }
    }

    // ---------------------------------------------------------------- folder_tags: dim with holes

    private static SceneDimView sceneDim;

    private static int parseColour(String s, int fallback) {
        try {
            return s == null || s.isEmpty() ? fallback : Color.parseColor(s);
        } catch (IllegalArgumentException e) {
            return fallback;
        }
    }

    private static void dim(JSONObject params) {
        final float to = (float) params.optDouble("to", 0.3);
        final double duration = params.optDouble("duration", 28 / 60.0);
        final int colour = parseColour(params.optString("colour", params.optString("color", "#FFFFFF")), Color.WHITE);
        final float labelScale = (float) params.optDouble("labelScale", 1.15), pillScale = (float) params.optDouble("pillScale", 1.05);
        final float radius = AndroidUtilities.dpf2((float) params.optDouble("radius", 4));
        final JSONArray keep = params.optJSONArray("keep");
        final long start = SystemClock.uptimeMillis(); // the beat's time: the script thread slept until it
        final float ts = PromoDemo.timeScale();
        final long durationReal = (long) (duration * 1000 * ts);
        PromoDemoScript.ui(() -> {
            final ViewGroup decor = (ViewGroup) LaunchActivity.instance.getWindow().getDecorView();
            final JSONArray log = new JSONArray();
            if (sceneDim == null || !sceneDim.isAttachedToWindow()) {
                final List<RectF> holes = PromoDemoFolderTags.holes(keep, labelScale, pillScale, log);
                sceneDim = new SceneDimView(decor.getContext(), holes, radius, colour);
                sceneDim.setElevation(AndroidUtilities.dp(900));
                decor.addView(sceneDim, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
            }
            sceneDim.animateTo(1f - to, start, durationReal, ts);
            PromoDemoScript.log(PromoDemoScript.obj("event", "effect", "name", "dim", "to", to, "duration", duration, "colour", PromoDemoFolderTags.hex(colour),
                    "labelScale", labelScale, "pillScale", pillScale, "holes", log.length() > 0 ? log : null, "density", AndroidUtilities.density));
            return null;
        });
    }

    /** A colour over the whole window at an alpha that moves from its current value to a target on the demo clock, minus the holes. */
    private static final class SceneDimView extends View {
        private final List<RectF> holes;
        private final float radius;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path path = new Path();
        private int builtW = -1, builtH = -1, builtHoles = -1;
        private float from, target, value;
        private long start, durationReal;
        private float ts = 1f;
        private boolean running;

        SceneDimView(android.content.Context context, List<RectF> holes, float radius, int colour) {
            super(context);
            this.holes = holes;
            this.radius = radius;
            paint.setColor(colour);
            setClickable(false);
        }

        void animateTo(float target, long start, long durationReal, float ts) {
            this.from = value;
            this.target = target;
            this.start = start;
            this.durationReal = Math.max(1, durationReal);
            this.ts = ts;
            running = true;
            invalidate();
        }

        private void step() {
            final long now = SystemClock.uptimeMillis();
            final double p = Math.min(1.0, Math.max(0.0, (now - start) / (double) durationReal));
            value = from + (target - from) * PromoDemoFolderTags.ease(p);
            if (p >= 1.0 && running) {
                running = false;
                value = target;
                if (target <= 0f) {
                    post(() -> {
                        final ViewGroup parent = (ViewGroup) getParent();
                        if (parent != null) parent.removeView(this);
                        if (sceneDim == this) sceneDim = null;
                    });
                }
            }
        }

        @Override
        protected void onDraw(Canvas canvas) {
            step();
            if (builtW != getWidth() || builtH != getHeight() || builtHoles != holes.size()) {
                // The window minus the UNION of the holes. Holes of neighbouring pills overlap once they are sized for
                // the grown pill: as counter-clockwise sub-paths of one winding path the overlap was filled again, so
                // the facing ends of two pills were dimmed and a grown pill was cut flat there (stage-2 review).
                final Path union = new Path(), one = new Path();
                for (RectF h : holes) {
                    one.rewind();
                    one.addRoundRect(h, radius, radius, Path.Direction.CW);
                    union.op(one, Path.Op.UNION);
                }
                path.rewind();
                path.setFillType(Path.FillType.WINDING);
                path.addRect(0, 0, getWidth(), getHeight(), Path.Direction.CW);
                path.op(union, Path.Op.DIFFERENCE);
                builtW = getWidth();
                builtH = getHeight();
                builtHoles = holes.size();
            }
            paint.setAlpha(Math.round(255 * Math.max(0f, Math.min(1f, value))));
            canvas.drawPath(path, paint);
            if (running) {
                postInvalidateOnAnimation();
            }
        }
    }

    // ---------------------------------------------------------------- folder_tags: spotlight on one folder

    private static void spotlight(JSONObject params) {
        final String folder = params.optString("folder", null);
        final int folderIndex = params.optInt("folderIndex", -1);
        final float labelScale = (float) params.optDouble("labelScale", 1.15), pillScale = (float) params.optDouble("pillScale", 1.05);
        final double in = params.optDouble("in", 13 / 60.0), hold = params.optDouble("hold", 2 / 60.0), out = params.optDouble("out", 14 / 60.0);
        final String colour = params.optString("colour", params.optString("color", "folder"));
        final long start = SystemClock.uptimeMillis();
        final float ts = PromoDemo.timeScale();
        PromoDemoScript.ui(() -> {
            final PromoDemoFolderTags.Target t = PromoDemoFolderTags.resolveFolder(folder, folderIndex);
            final int color = "folder".equals(colour) ? t.color : parseColour(colour, t.color);
            final JSONArray pills = new JSONArray();
            for (PromoDemoFolderTags.Item p : t.pills) pills.put(p.json());
            PromoDemoScript.log(PromoDemoScript.obj("event", "effect", "name", "spotlight", "folder", t.label.title, "tab", t.label.tab, "filter", t.label.filter,
                    "colour", PromoDemoFolderTags.hex(color), "labelScale", labelScale, "pillScale", pillScale, "in", in, "hold", hold, "out", out,
                    "label", t.label.json(), "pills", pills));
            new Spotlight(t, color, labelScale, pillScale, in, hold, out, start, ts).start();
            return null;
        });
    }

    /** Drives the spotlight state frame by frame on the demo clock and redraws the views that read it. */
    private static final class Spotlight implements Choreographer.FrameCallback {
        private final PromoDemoFolderTags.Target target;
        private final int color;
        private final float labelScale, pillScale;
        private final double in, hold, out;
        private final long start;
        private final float ts;

        Spotlight(PromoDemoFolderTags.Target target, int color, float labelScale, float pillScale, double in, double hold, double out, long start, float ts) {
            this.target = target;
            this.color = color;
            this.labelScale = labelScale;
            this.pillScale = pillScale;
            this.in = in;
            this.hold = hold;
            this.out = out;
            this.start = start;
            this.ts = ts;
        }

        void start() {
            doFrame(0);
        }

        @Override
        public void doFrame(long frameTimeNanos) {
            final double t = (SystemClock.uptimeMillis() - start) / 1000.0 / ts; // clip seconds since the beat
            final float p;
            boolean done = false;
            if (t < in) {
                p = PromoDemoFolderTags.ease(in > 0 ? t / in : 1);
            } else if (t < in + hold) {
                p = 1f;
            } else if (t < in + hold + out) {
                p = 1f - PromoDemoFolderTags.ease(out > 0 ? (t - in - hold) / out : 1);
            } else {
                p = 0f;
                done = true;
            }
            if (done) {
                PromoDemoFolderTags.setSpotlight(target.label.tab, target.label.filter, color, labelScale, pillScale, 0f);
                PromoDemoFolderTags.invalidateSpotlight();
                PromoDemoFolderTags.clearSpotlight();
                return;
            }
            PromoDemoFolderTags.setSpotlight(target.label.tab, target.label.filter, color, labelScale, pillScale, p);
            PromoDemoFolderTags.invalidateSpotlight();
            Choreographer.getInstance().postFrameCallback(this);
        }
    }
}

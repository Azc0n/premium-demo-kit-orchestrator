package org.telegram.messenger.promodemo;

import android.graphics.*;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ImageReceiver;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.BackupImageView;
import org.telegram.ui.Components.AnimatedFileDrawable;

/** A single decoded timeline follows the row, the chat header and the first profile photo. */
public final class PromoDemoAvatarFlight extends View {
    private static volatile PromoDemoAvatarFlight active;
    // Let the gallery reach the enlarged header's diameter before surrendering the floating layer.
    private static final float PROFILE_REVEAL = 3.825f;
    private boolean blockedReset;

    /** Offscreen avatar cells rewind their video while a new page opens. The active page still owns it. */
    public static boolean keepPlaying(AnimatedFileDrawable source) {
        final PromoDemoAvatarFlight flight = active;
        if (flight == null || flight.decoder != source || flight.finished) return false;
        final float t = flight.clipTime();
        if (t < 3.70f || t >= 7.47f) return false;
        if (!flight.blockedReset) {
            flight.blockedReset = true;
            PromoDemoScript.log(PromoDemoScript.obj("event", "avatar rewind deferred", "t", t, "ms", source.getCurrentProgressMs()));
        }
        return true;
    }
    private final AnimatedFileDrawable decoder;
    private final RectF destination = new RectF();
    private boolean transferred, finished;
    private int bitmapGeneration;
    private final ImageReceiver row;
    private ImageReceiver title;
    private final ViewGroup decor;
    private final float startX, startY, startR, dp;
    private final long zero;
    private final float timeScale;
    private final Paint content = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint ambient = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Matrix uv = new Matrix();
    private final int[] position = new int[2];
    private Bitmap last;
    private BitmapShader shader;
    private float landX, landY, landR;
    private boolean opened, landed;
    private int sample = -1;

    static void start(View cell, ImageReceiver row) {
        if (!(cell.getRootView() instanceof ViewGroup) || row.getBitmap() == null) return;
        final ViewGroup root = (ViewGroup) cell.getRootView();
        PromoDemoAvatarFlight flight = new PromoDemoAvatarFlight(root, row);
        if (active != null) active.finish();
        active = flight;
        root.addView(flight, new FrameLayout.LayoutParams(-1, -1));
    }

    private PromoDemoAvatarFlight(ViewGroup root, ImageReceiver receiver) {
        super(root.getContext());
        decor = root;
        row = receiver;
        decoder = receiver.getAnimation();
        if (decoder != null) {
            decoder.addSecondParentView(this);
            decoder.setInvalidateParentViewWithSecond(true);
        }
        dp = AndroidUtilities.density;
        row.getParentPosition(position);
        startX = position[0] + row.getCenterX();
        startY = position[1] + row.getCenterY();
        startR = row.getImageWidth() * .5f;
        landX = 81 * dp;
        landY = 80 * dp;
        landR = 21 * dp;
        zero = PromoDemoScript.clipT0();
        timeScale = PromoDemo.timeScale();
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        setClickable(false);
        setWillNotDraw(false);
    }

    private static float blend(float a, float b, float x) {
        float t = Math.min(1f, Math.max(0f, (x-a)/(b-a)));
        return t*t*t*(10f+t*(-15f+6f*t));
    }

    private static float mix(float a, float b, float t) { return a+(b-a)*t; }

    private float clipTime() {
        return (SystemClock.uptimeMillis() - zero) / (1000f * timeScale);
    }

    // Keep the chat title clear of the avatar. Leave the row text at its original position.
    // Translation is a draw transform, so no character reflow or text relayout occurs.
    public static float textShift(ImageReceiver receiver) {
        PromoDemoAvatarFlight f = active;
        if (f == null || f.finished || receiver == null) return 0f;
        // The preview moves over the untouched cell, as in the manual clip.
        if (receiver == f.row) return 0f;
        if (receiver == f.title) {
            float t = f.clipTime();
            return Math.max(0f, 138 * f.dp - f.landX - f.landR) *
                    blend(2.72f, 3.24f, t) * (1f - blend(3.84f, 4.16f, t));
        }
        return 0f;
    }

    // The profile takes the old title out of the hierarchy as soon as its animation starts.
    public static int headerOpacity() {
        PromoDemoAvatarFlight f = active;
        return f == null ? 255 : Math.round(255f * (1f - blend(3.630f, 3.765f, f.clipTime())));
    }

    private void refreshText(float t) {
        if (t < 2.34f && row.getParentView() != null) row.getParentView().postInvalidateOnAnimation();
        if (title != null && t > 2.71f && t < 4.21f && title.getParentView() != null) {
            android.view.ViewParent header = title.getParentView().getParent();
            if (header instanceof View) ((View) header).postInvalidateOnAnimation();
        }
    }

    private void finish() {
        if (finished) return;
        finished = true;
        if (active == this) active = null;
        if (decoder != null) decoder.removeSecondParentView(this);
        row.setVisible(true, true);
        if (title != null) title.setVisible(true, true);
        post(() -> decor.removeView(this));
    }

    @Override protected void onDetachedFromWindow() {
        finish();
        super.onDetachedFromWindow();
    }

    // Called from the native header and gallery, inside their existing clip and transforms.
    // Use the same frame during the crossfade instead of restarting a second video at zero.
    public static boolean drawProfileFrame(View owner, Canvas canvas, float inset, int width, int height, float radius) {
        PromoDemoAvatarFlight f = active;
        if (f == null || f.finished || owner.getRootView() != f.decor || width <= 0 || height <= 0) return false;
        final float t = f.clipTime();
        if (t < 3.74f || f.last == null || f.last.isRecycled() || f.shader == null) return false;
        if (t < PROFILE_REVEAL) { owner.postInvalidateOnAnimation(); return true; }
        if (!f.transferred) {
            f.transferred = true;
            f.invalidate();
            PromoDemoScript.log(PromoDemoScript.obj("event", "avatar profile handoff", "t", t,
                    "ms", f.decoder == null ? -1 : f.decoder.getCurrentProgressMs()));
        }
        f.destination.set(inset, inset, width - inset, height - inset);
        final float scale = Math.max(f.destination.width() / f.last.getWidth(), f.destination.height() / f.last.getHeight());
        f.uv.setScale(scale, scale);
        f.uv.postTranslate((width - f.last.getWidth() * scale) * .5f, (height - f.last.getHeight() * scale) * .5f);
        f.shader.setLocalMatrix(f.uv);
        canvas.drawRoundRect(f.destination, radius, radius, f.content);
        owner.postInvalidateOnAnimation();
        return true;
    }

    @Override protected void onDraw(Canvas canvas) {
        float t = clipTime();
        if (finished || t > 7.96f) {
            finish();
            return;
        }
        postInvalidateOnAnimation();
        if (t < .355f) return;
        if (t > 1.6f && title == null) {
            ChatActivity chat = PromoDemoTargets.chat();
            if (chat != null && chat.getAvatarContainer() != null) {
                BackupImageView icon = chat.getAvatarContainer().getAvatarImageView();
                if (icon != null && icon.getWidth() > 0) {
                    title = icon.getImageReceiver();
                    title.setVisible(false,true);
                }
            }
        }
        if (title != null && t > 2.13f && title.getImageWidth() > 0) {
            title.getParentPosition(position);
            float x = position[0] + title.getCenterX();
            if (Math.abs(x - 81*dp) < 4*dp) {
                landX = x;
                landY = position[1] + title.getCenterY();
                landR = title.getImageWidth() * .5f;
            }
        }
        refreshText(t);
        float lift = blend(.355f,.815f,t);
        // Ease in with a broad centre and a softer deceleration over 40 frames.
        float q = Math.max(0f, Math.min(1f, (t-1.765f)/.665f));
        float travel = q*q*(3f-2f*q);
        float arc = 4f*travel*(1f-travel);
        float expand = blend(2.72f,3.24f,t);
        float x = mix(mix(startX,65*dp,lift),landX,travel) + dp*35f*arc;
        float y = mix(startY,landY,travel);
        float r = mix(mix(startR,60*dp,lift),landR,travel) + 3.5f*dp*arc;
        y = mix(y,109*dp,expand);
        x = mix(x,84*dp,expand);
        r = mix(r,54*dp,expand);
        float depth = Math.max(lift*(1-travel),expand);
        // The receiver is hidden while we own this draw. Pump the animation here
        // so the decoder still swaps its ready frame at its Choreographer cadence.
        AnimatedFileDrawable video = decoder;
        if (video != null && !video.isRecycled()) {
            if (!video.isRunning()) video.start();
            video.updateCurrentFrame(System.currentTimeMillis(), false);
            int step = (int)(t*5);
            if (step != sample) {
                sample = step;
                PromoDemoScript.log(PromoDemoScript.obj("event","avatar sample","t",t,"ms",video.getCurrentProgressMs(),"state",video.promoDemoState()));
            }
        }
        Bitmap src = video != null && !video.isRecycled() ? video.getAnimatedBitmap() : row.getBitmap();
        if (src != null && !src.isRecycled()) {
            if (last != src || bitmapGeneration != src.getGenerationId()) {
                last = src;
                bitmapGeneration = src.getGenerationId();
                shader = new BitmapShader(src,Shader.TileMode.CLAMP,Shader.TileMode.CLAMP);
                content.setShader(shader);
            }
        }
        // The profile draws this frame in its own layer once its transition begins.
        if (transferred || t > PROFILE_REVEAL + .017f || last == null || last.isRecycled()) return;
        if (!opened) {
            opened = true;
            row.setVisible(false,true);
            PromoDemoScript.log(PromoDemoScript.obj("event","avatar flight","x",startX/dp,"y",startY/dp,"diameter",2*startR/dp,"source",last.getWidth()));
        }
        if (!landed && t>2.44f) {
            landed = true;
            row.setVisible(true,true);
            PromoDemoScript.log(PromoDemoScript.obj("event","avatar landed","x",landX/dp,"y",landY/dp,"diameter",2*landR/dp,"source",last.getWidth()));
        }
        if (depth > .002f) {
            float pad = dp*14*depth;
            ambient.setShader(new RadialGradient(x,y+dp*4*depth,r+pad,
                new int[]{0x42000000,0x35000000,0x10000000,0},
                new float[]{0f, Math.max(.02f,(r-pad*.42f)/(r+pad)),(r+pad*.42f)/(r+pad),1f},
                Shader.TileMode.CLAMP));
            ambient.setAlpha(Math.round(255*depth));
            canvas.drawCircle(x,y+dp*4*depth,r+pad,ambient);
        }
        float scale=2*r / Math.min(last.getWidth(),last.getHeight());
        uv.setScale(scale,scale);
        uv.postTranslate(x-last.getWidth()*scale*.5f,y-last.getHeight()*scale*.5f);
        shader.setLocalMatrix(uv);
        canvas.drawCircle(x,y,r,content);
    }
}

package org.telegram.messenger.promodemo;

import android.graphics.*;
import android.view.View;
import android.os.SystemClock;
import android.os.Build;
import org.telegram.messenger.AndroidUtilities;
import org.json.JSONArray;

/** Render the current layout of each message into a native Android render
 * node during a scripted translation. Only glyphs are affected. Reply, date,
 * reactions and the material behind the message stay in focus. */
public final class PromoDemoTranslationSweep {
    private PromoDemoTranslationSweep() {}
    public interface Text { void draw(Canvas canvas); }
    public static float progress() {
        PromoDemoScript s = PromoDemoScript.current();
        if (!PromoDemo.isEnabled() || s == null || !"translations".equals(s.feature)
                || Build.VERSION.SDK_INT < 31) return -1f;
        PromoDemoProfile p = PromoDemo.getProfile();
        if (p == null || p.raw == null) return -1f;
        JSONArray waves = p.raw.optJSONArray("translationSweeps");
        if (waves == null) return -1f;
        double frame = (SystemClock.uptimeMillis() - PromoDemoScript.clipT0()) * .060 / PromoDemo.timeScale();
        for (int i=0; i<waves.length(); i++) {
            JSONArray range = waves.optJSONArray(i);
            if (range == null) continue;
            double a=range.optDouble(0), b=range.optDouble(1);
            if (frame >= a && frame <= b && b>a) return (float)((frame-a)/(b-a));
        }
        return -1f;
    }
    private static float smooth(float x) {
        x=Math.max(0f,Math.min(1f,x));
        return x*x*(3f-2f*x);
    }
    @android.annotation.TargetApi(31)
    public static void draw(View view, Canvas canvas, float t, Text content) {
        final int w=view.getWidth(), h=view.getHeight();
        float strength=smooth(t*3.3f)*smooth((1f-t)*3.55f);
        // Fold text gently into the travelling highlight before the new
        // language expands at the original baseline.
        float fold=smooth((t-.08f)*2.25f)*smooth((.91f-t)*2.85f);
        view.postInvalidateOnAnimation();
        if (strength<.01f || w<=0 || h<=0 || !canvas.isHardwareAccelerated()) {
            content.draw(canvas);
            return;
        }
        RenderNode glyphs=new RenderNode("Translated text");
        glyphs.setPosition(0,0,w,h);
        glyphs.setClipToBounds(false);
        float px=AndroidUtilities.density;
        float radius=Math.max(.35f,5.2f*px*strength);
        glyphs.setPivotY(.5f*h);
        glyphs.setScaleY(1f-.58f*fold);
        glyphs.setRenderEffect(RenderEffect.createBlurEffect(radius,radius,Shader.TileMode.DECAL));
        Canvas rc=glyphs.beginRecording(w,h);
        try {
            content.draw(rc);
            float halo=px*142f;
            float center=-halo+(w+2*halo)*t;
            int shade=Color.argb(Math.round(255*(1f-.53f*strength)),0,0,0);
            Paint mask=new Paint(Paint.ANTI_ALIAS_FLAG);
            mask.setShader(new LinearGradient(center-halo,0,center+halo,0,
                new int[]{shade,Color.BLACK,shade},null,Shader.TileMode.CLAMP));
            mask.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_IN));
            rc.save();
            rc.rotate(-13f,w/2f,h/2f);
            rc.drawRect(-h,-w,w+h,h+w,mask);
            rc.restore();
        } finally {
            glyphs.endRecording();
        }
        canvas.drawRenderNode(glyphs);
    }
}

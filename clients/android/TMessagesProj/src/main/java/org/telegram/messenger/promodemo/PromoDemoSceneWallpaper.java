package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.util.Log;
import java.util.HashMap;
import java.util.Iterator;
import org.json.JSONObject;
import org.telegram.messenger.ApplicationLoader;

/** Portrait artwork supplied with the demo profiles. Each window retains the same bitmap
 * through chat relayouts, including the keyboard and composer height changes. */
public final class PromoDemoSceneWallpaper {
    private static PromoDemoProfile cached;
    private static final HashMap<String, BitmapDrawable> backgrounds = new HashMap<>();
    private static final HashMap<Long, String> peers = new HashMap<>();
    private static final HashMap<String, String> themes = new HashMap<>();

    private static final HashMap<String,BitmapDrawable> swatches = new HashMap<>();
    private static PromoDemoProfile thumbSource;

    static void cacheThumbnails(PromoDemoProfile p) {
        if (p == null || p.raw == null || thumbSource == p) return;
        JSONObject byTheme = p.raw.optJSONObject("sceneWallpaperByTheme");
        if (byTheme == null) return;
        swatches.clear();
        BitmapFactory.Options opts = new BitmapFactory.Options();
        opts.inSampleSize = 4;
        opts.inScaled = false;
        for (Iterator<String> keys = byTheme.keys(); keys.hasNext();) {
            String key = keys.next();
            String path = byTheme.optString(key);
            try {
                Bitmap b = BitmapFactory.decodeFile(p.resolve(path).getAbsolutePath(), opts);
                if (b == null) continue;
                BitmapDrawable thumb = new BitmapDrawable(ApplicationLoader.applicationContext.getResources(), b);
                thumb.setFilterBitmap(true);
                swatches.put(key,thumb);
            } catch (Exception problem) { Log.e("DemoArtwork",path,problem); }
        }
        thumbSource=p;
        Log.i("DemoArtwork","theme previews " + swatches.size());
    }

    public static boolean drawPreview(android.graphics.Canvas c, android.graphics.Path path,
            String emoji, int w, int h, float alpha) {
        if (!PromoDemo.isEnabled() || thumbSource == null || thumbSource != PromoDemo.getProfile()) return false;
        BitmapDrawable thumb = swatches.get(emoji);
        if (thumb == null || w<=0 || h<=0) return false;
        int width = thumb.getBitmap().getWidth(), height = thumb.getBitmap().getHeight();
        float zoom = Math.max(w / (float) width, h / (float) height);
        int dx = Math.round((width * zoom - w) * .5f), dy = Math.round((height * zoom - h) * .5f);
        int sc = c.save();
        c.clipPath(path);
        thumb.setBounds(-dx,-dy,w+dx,h+dy);
        thumb.setAlpha(Math.round(255*alpha));
        thumb.draw(c);
        c.restoreToCount(sc);
        return true;
    }

    private static BitmapDrawable bitmap(PromoDemoProfile p, String file) {
        if (file == null || file.isEmpty()) return null;
        BitmapDrawable drawable = backgrounds.get(file);
        if (drawable != null) return drawable;
        try {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inScaled = false;
            Bitmap b = BitmapFactory.decodeFile(p.resolve(file).getAbsolutePath(), opts);
            if (b == null) throw new IllegalStateException("Unreadable " + file);
            drawable = new BitmapDrawable(ApplicationLoader.applicationContext.getResources(), b);
            drawable.setFilterBitmap(true);
            drawable.setDither(true);
            backgrounds.put(file, drawable);
            Log.i("DemoArtwork", file+" "+b.getWidth()+"x"+b.getHeight());
            return drawable;
        } catch (Exception e) {
            Log.e("DemoArtwork", file, e);
            return null;
        }
    }

    public static Drawable forChat(long did, String theme, boolean photo) {
        if (!PromoDemo.isEnabled()) return null;
        PromoDemoProfile p = PromoDemo.getProfile();
        if (p == null || p.raw == null || !p.raw.has("sceneWallpaper")) return null;
        if (p.raw.has("wallpaperUpload") && photo) return null;
        if (p != cached) {
            cached = p;
            backgrounds.clear();
            peers.clear();
            themes.clear();
            JSONObject byPeer = p.raw.optJSONObject("sceneWallpaperByPeer");
            if (byPeer != null && PromoDemo.getSeeder() != null) {
                for (Iterator<String> names = byPeer.keys(); names.hasNext();) {
                    String name = names.next();
                    long id = PromoDemo.getSeeder().dialogId(name);
                    if (id != 0) peers.put(id, byPeer.optString(name));
                }
            }
            JSONObject byTheme = p.raw.optJSONObject("sceneWallpaperByTheme");
            if (byTheme != null) {
                for (Iterator<String> keys = byTheme.keys(); keys.hasNext();) {
                    String key = keys.next();
                    themes.put(key, byTheme.optString(key));
                }
            }
        }
        String file = theme == null ? null : themes.get(theme);
        if (file == null) file = peers.get(did);
        if (file == null) file = p.raw.optString("sceneWallpaper");
        return bitmap(p, file);
    }
}

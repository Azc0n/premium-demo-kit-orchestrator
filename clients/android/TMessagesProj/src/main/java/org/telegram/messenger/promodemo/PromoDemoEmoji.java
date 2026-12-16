package org.telegram.messenger.promodemo;

import org.telegram.ui.Components.AnimatedEmojiDrawable;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.tgnet.TLRPC;

import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;

/**
 * The animated_emoji clip (pipeline/clips/animated_emoji): installed animated emoji packs offline. Profile key
 * {@code "emojiPacks": [{"title", "shortName", "dir"}]}, each dir holding {@code <nn>_<alt>.tgs} files in pack order.
 * <ul>
 * <li>{@link #installedPacks}: the packs as {@code messages.stickerSet}s of animated custom emoji documents (built once;
 * MediaDataController.loadStickers(TYPE_EMOJIPACKS) takes them instead of the cache / server), every item also a
 * profile custom emoji "pack:&lt;shortName&gt;/&lt;n&gt;" for message texts ({@code [😎](tg://emoji?name=pack:Telemoji/32)}).</li>
 * <li>{@link #packDocument}: item {@code n} (1-based) or the first item whose alt is {@code key} — the emoji.tile target.</li>
 * </ul>
 */
public final class PromoDemoEmoji {

    private static final String TAG = PromoDemo.TAG;

    private static ArrayList<TLRPC.TL_messages_stickerSet> packs;
    private static final HashMap<String, TLRPC.TL_messages_stickerSet> byShortName = new HashMap<>();

    public static boolean panelTake() {
        final PromoDemoProfile p = PromoDemo.isEnabled() ? PromoDemo.getProfile() : null;
        return p != null && p.raw != null && p.raw.optBoolean("panelTake", false);
    }

    // Retain the real keyboard drawables in the same account/cache as the
    // actual grid. This removes cold-load holes on the first visible row.
    // Animated keyboard packs contain TGS documents and no server-generated small images.
    // Decode one native thumbnail per pack on the worker queue before opening the keyboard.
    private static final HashMap<Long, android.graphics.Bitmap> tabFrames = new HashMap<>();
    private static final android.graphics.Paint tabPaint = new android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG);
    private static final android.graphics.Rect tabBounds = new android.graphics.Rect();

    private static void renderTabFrames(HashMap<Long, File> sources) {
        final int size = Math.max(48, org.telegram.messenger.AndroidUtilities.dp(24));
        org.telegram.messenger.Utilities.globalQueue.postRunnable(() -> {
            final HashMap<Long, android.graphics.Bitmap> rendered = new HashMap<>();
            for (java.util.Map.Entry<Long, File> entry : sources.entrySet()) {
                final File file = entry.getValue();
                org.telegram.ui.Components.RLottieNative animation = null;
                try (java.io.DataInputStream in = new java.io.DataInputStream(new java.io.FileInputStream(file))) {
                    // The seeder already decompressed the TGS into the normal document cache.
                    byte[] json = new byte[(int) file.length()];
                    in.readFully(json);
                    animation = org.telegram.ui.Components.RLottieNative.createFromRawJson(
                            new String(json, java.nio.charset.StandardCharsets.UTF_8));
                    if (animation == null) continue;
                    android.graphics.Bitmap frame = android.graphics.Bitmap.createBitmap(size, size, android.graphics.Bitmap.Config.ARGB_8888);
                    animation.getFrame(0, frame, true);
                    rendered.put(entry.getKey(), frame);
                } catch (Exception e) {
                    Log.w(TAG, "Tab thumbnail " + entry.getKey(), e);
                } finally {
                    if (animation != null) animation.recycle();
                }
            }
            org.telegram.messenger.AndroidUtilities.runOnUIThread(() -> {
                tabFrames.putAll(rendered);
                PromoDemoScript.log(PromoDemoScript.obj("event", "keyboard tab frames", "count", rendered.size()));
            });
        });
    }

    /** Draw in the native tab's measured bounds. Leave ordinary tabs and other demos untouched. */
    public static boolean drawTabFrame(android.graphics.Canvas canvas, android.view.View child, long documentId) {
        if (tabFrames.isEmpty() || !panelTake()) return false;
        final android.graphics.Bitmap bmp = tabFrames.get(documentId);
        if (bmp == null || bmp.isRecycled()) return false;
        tabBounds.set(child.getLeft(), child.getTop(), child.getRight(), child.getBottom());
        canvas.drawBitmap(bmp, null, tabBounds, tabPaint);
        return true;
    }

    private static android.view.View warmSink;
    public static void prepareKeyboard(org.telegram.ui.Components.ChatActivityEnterView enter) {
        if (!panelTake()) return;
        if (VisualClock.option("turnSmile",0)>0 && android.os.SystemClock.uptimeMillis() < PromoDemoScript.clipT0()
                && enter.promoDemoEmojiAnchor()!=null) {
            new ButtonSpin(enter.promoDemoEmojiAnchor()).arm();
        }
        if (warmSink == null && installedPacks() != null) {
            warmSink = new android.view.View(enter.getContext().getApplicationContext());
            final int account = org.telegram.messenger.UserConfig.selectedAccount;
            int tabs = 0, tiles = 0;
            final HashMap<Long, File> tabSources = new HashMap<>();
            // The strip has its own drawables. Queue one thumbnail per tab before the grid.
            for (TLRPC.TL_messages_stickerSet pack : installedPacks()) {
                if (pack == null || pack.set == null || pack.documents.isEmpty()) continue;
                TLRPC.Document thumb = pack.documents.get(0);
                for (TLRPC.Document doc : pack.documents) {
                    if (doc.id == pack.set.thumb_document_id) {
                        thumb = doc;
                        break;
                    }
                }
                AnimatedEmojiDrawable.make(account, AnimatedEmojiDrawable.CACHE_TYPE_TAB_STRIP, thumb).addView(warmSink);
                tabSources.put(thumb.id, org.telegram.messenger.FileLoader.getInstance(account).getPathToAttach(thumb, true));
                tabs++;
            }
            renderTabFrames(tabSources);
            // Only these packs enter the viewport during the recorded scroll.
            for (TLRPC.TL_messages_stickerSet pack : installedPacks()) {
                if (pack == null || pack.set == null) continue;
                final String name = pack.set.short_name;
                if (!"Telemoji".equals(name) && !"LoveIcons".equals(name)
                        && !"MadEmoji".equals(name) && !"RoboEmoji".equals(name)) continue;
                for (TLRPC.Document doc : pack.documents) {
                    AnimatedEmojiDrawable.make(account, AnimatedEmojiDrawable.CACHE_TYPE_KEYBOARD, doc).addView(warmSink);
                    tiles++;
                }
            }
            PromoDemoScript.log(PromoDemoScript.obj("event", "keyboard emoji preloaded", "tabs", tabs, "tiles", tiles));
        }

        // During IME handoff Android first removes the popup, then animates the
        // system surface over an empty window. Retain its last drawn content
        // underneath the keyboard until the window has been covered.
        android.view.View panel = enter.getEmojiView();
        if (panel == null || !panel.isShown() || panel.getWidth() <= 0 || panel.getHeight() <= 0) return;
        final android.view.View root = enter.getRootView();
        int[] a = new int[2], b = new int[2];
        panel.getLocationInWindow(a); root.getLocationInWindow(b);
        android.graphics.Bitmap last = android.graphics.Bitmap.createBitmap(panel.getWidth(), panel.getHeight(), android.graphics.Bitmap.Config.ARGB_8888);
        panel.draw(new android.graphics.Canvas(last));
        final android.graphics.drawable.BitmapDrawable image = new android.graphics.drawable.BitmapDrawable(root.getResources(), last);
        image.setBounds(a[0]-b[0], a[1]-b[1], a[0]-b[0]+last.getWidth(), a[1]-b[1]+last.getHeight());
        root.getOverlay().add(image);
        root.postDelayed(() -> {
            root.getOverlay().remove(image);
        }, PromoDemo.scaledDuration(490));
    }

    // The phone keyboard is a separate system surface. A non-focusable
    // in-app popup places this artwork above the IME while preserving typing.
    private static final class ButtonSpin extends android.view.View {
        private final android.view.View anchor;
        private android.widget.PopupWindow window;
        private final android.graphics.Path face = new android.graphics.Path();
        private final android.graphics.Paint paint = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
        private final android.graphics.Matrix projection = new android.graphics.Matrix();
        private final float[] matrix = new float[9];
        private final int[] at = new int[2], origin = new int[2];
        private int nativeVisibility = VISIBLE;
        private boolean hidden;
        private final float[] frames={68,70,72,74,76,78,80,82,84,85,86,88,90,92,94,96,98,100,102,104,106,107,108,110,112,114,116,118,120,122,124,126,128,130,133};
        private final float[] size={21,31,65,101,132,156,172,186,195,198,201,204,205,206,206,206,206,206,206,206,206,206,206,206,205,200,190,175,151,122,87,56,36,25,21};
        private final float[] yaw={0,1,3,6,12,24,42,62,81,90,99,119,139,156,171,180,192,207,225,243,261,270,279,297,315,332,345,354,359,360,360,360,360,360,360};
        ButtonSpin(android.view.View anchor) {
            super(anchor.getContext());
            this.anchor=anchor;
            face.setFillType(android.graphics.Path.FillType.EVEN_ODD);
            face.addCircle(0,0,109,android.graphics.Path.Direction.CW);
            face.addCircle(0,0,93,android.graphics.Path.Direction.CW);
            for (int cx : new int[]{-34,34}) face.addOval(cx-14,-36,cx+14,-5,android.graphics.Path.Direction.CW);
            android.graphics.Path arc = new android.graphics.Path(), rim = new android.graphics.Path();
            arc.moveTo(-38,26); arc.cubicTo(-20,53,20,53,38,26);
            paint.setStyle(android.graphics.Paint.Style.STROKE);
            paint.setStrokeWidth(16); paint.setStrokeCap(android.graphics.Paint.Cap.ROUND);
            paint.getFillPath(arc,rim); face.addPath(rim);
            paint.setStyle(android.graphics.Paint.Style.FILL);
        }
        private float frame() {
            return (android.os.SystemClock.uptimeMillis()-PromoDemoScript.clipT0())*.060f/PromoDemo.timeScale();
        }
        void arm() {
            if (!anchor.isAttachedToWindow()) return;
            float t=frame();
            if (t<38f) { anchor.postDelayed(this::arm, PromoDemo.scaledDuration((long)((38-t)*1000/60))); return; }
            if (t>66f) return;
            anchor.getLocationOnScreen(at);
            int y=at[1]+anchor.getHeight()/2;
            int extent=org.telegram.messenger.AndroidUtilities.dp(84);
            window=new android.widget.PopupWindow(this,extent,extent,false);
            window.setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(0));
            window.setAnimationStyle(0);window.setTouchable(false);
            window.setFocusable(false);window.setClippingEnabled(false);
            window.setInputMethodMode(android.widget.PopupWindow.INPUT_METHOD_NOT_NEEDED);
            window.showAtLocation(anchor.getRootView(), android.view.Gravity.TOP|android.view.Gravity.LEFT,0,y-extent/2);
            PromoDemoScript.log(PromoDemoScript.obj("event","emoji spin","atFrame",t,"anchorY",y));
        }
        private void close() {
            if (hidden) {anchor.setVisibility(nativeVisibility);hidden=false;}
            if (window!=null) { android.widget.PopupWindow p=window; window=null; post(p::dismiss); }
        }
        @Override protected void onDraw(android.graphics.Canvas c) {
            super.onDraw(c);
            float t=frame();
            if (t>=133f || !anchor.isAttachedToWindow()) {close();return;}
            postInvalidateOnAnimation();
            if (t<68f) return;
            if (!hidden) {nativeVisibility=anchor.getVisibility();anchor.setVisibility(INVISIBLE);hidden=true;}
            int n=0;while(n<frames.length-2 && frames[n+1]<=t)n++;
            float q=(t-frames[n])/(frames[n+1]-frames[n]);
            float diam=size[n]+q*(size[n+1]-size[n]), angle=yaw[n]+q*(yaw[n+1]-yaw[n]);
            // Keep the original easing and turn while staying inside the composer button.
            float depth=Math.max(0f, Math.min(1f, (diam-21f)/185f));
            diam=21f+28f*depth;
            getLocationOnScreen(origin); anchor.getLocationOnScreen(at);
            float unit=org.telegram.messenger.AndroidUtilities.density;
            c.translate(at[0]-origin[0]+anchor.getWidth()*.5f,
                        at[1]-origin[1]+anchor.getHeight()*.5f);
            c.scale(unit*diam/218f,unit*diam/218f);
            float rad=(float)Math.toRadians(angle),co=(float)Math.cos(rad),si=(float)Math.sin(rad);
            float blend=Math.max(0,Math.min(1,depth*1.45f));
            int light=androidx.core.graphics.ColorUtils.blendARGB(0xff84818a,0xffffe1f2,blend);
            int cool=androidx.core.graphics.ColorUtils.blendARGB(0xff77777f,0xff9e97c5,blend);
            int mid=androidx.core.graphics.ColorUtils.blendARGB(cool,light,.53f+.16f*si);
            int slices=Math.max(3,Math.round(27f*Math.abs(si)*depth));
            for(int i=0;i<=slices;i++) {
                float z=(i*20f/slices-10f)*(co<0?-1f:1f);
                float perspective=1850;
                matrix[0]=co;matrix[1]=0;matrix[2]=z*si;
                matrix[3]=0;matrix[4]=1;matrix[5]=0;
                matrix[6]=si/perspective;matrix[7]=0;matrix[8]=1-z*co/perspective;
                projection.setValues(matrix);
                if (i==0 || i==slices) {
                    paint.setShader(new android.graphics.LinearGradient(-110,-94,100,103,new int[]{cool,mid,light,mid,cool},
                        new float[]{0,.34f,.52f,.75f,1},android.graphics.Shader.TileMode.CLAMP));
                } else if(i==1) {
                    paint.setShader(new android.graphics.LinearGradient(0,-110,0,110,new int[]{mid,cool,0xff837eaa,mid,cool},
                        null,android.graphics.Shader.TileMode.CLAMP));
                }
                c.save();c.concat(projection);c.drawPath(face,paint);c.restore();
            }
        }
    }

    private PromoDemoEmoji() {
    }

    /** The profile's emoji packs (null without the key or outside demo mode). */
    public static synchronized ArrayList<TLRPC.TL_messages_stickerSet> installedPacks() {
        if (packs != null) {
            return packs;
        }
        final PromoDemoProfile p = PromoDemo.isEnabled() ? PromoDemo.getProfile() : null;
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final JSONArray list = p != null && p.raw != null ? p.raw.optJSONArray("emojiPacks") : null;
        if (list == null || seeder == null) {
            return null;
        }
        final ArrayList<TLRPC.TL_messages_stickerSet> result = new ArrayList<>();
        packs = result; // re-entry from customEmoji("pack:…") while building returns the packs built so far
        for (int i = 0; i < list.length(); i++) {
            final JSONObject e = list.optJSONObject(i);
            final File dir = e != null ? new File(p.dir, e.optString("dir", "")) : null;
            final File[] files = dir != null ? dir.listFiles((d, name) -> name.endsWith(".tgs")) : null;
            if (files == null || files.length == 0) {
                Log.w(TAG, "emojiPacks: no TGS files in " + dir);
                continue;
            }
            Arrays.sort(files, (a, b) -> a.getName().compareTo(b.getName()));
            final String shortName = e.optString("shortName", "pack" + i);
            final TLRPC.TL_stickerSet set = new TLRPC.TL_stickerSet();
            set.id = 0x7e20_0000_0000_0000L + i + 1;
            set.access_hash = 0x5eed_0000_0000L + i;
            set.title = e.optString("title", shortName);
            set.short_name = shortName;
            set.emojis = true;
            set.installed_date = (int) (System.currentTimeMillis() / 1000) - 86400 * (i + 1);
            set.flags |= 1; // installed_date (the booleans set their own flags on serialization)
            set.hash = 0x1000 + i;
            final TLRPC.TL_inputStickerSetID input = new TLRPC.TL_inputStickerSetID();
            input.id = set.id;
            input.access_hash = set.access_hash;
            final TLRPC.TL_messages_stickerSet s = new TLRPC.TL_messages_stickerSet();
            s.set = set;
            for (int n = 1; n <= files.length; n++) {
                final File f = files[n - 1];
                final String base = f.getName().substring(0, f.getName().length() - 4);
                final int us = base.indexOf('_');
                final String alt = us >= 0 && us + 1 < base.length() ? base.substring(us + 1) : "🙂";
                final TLRPC.Document doc = seeder.packEmoji(shortName, n, f, alt, input);
                if (doc == null) {
                    continue;
                }
                s.documents.add(doc);
                final TLRPC.TL_stickerPack pack = new TLRPC.TL_stickerPack();
                pack.emoticon = alt;
                pack.documents.add(doc.id);
                s.packs.add(pack);
            }
            set.count = s.documents.size();
            if (!s.documents.isEmpty()) {
                set.thumb_document_id = s.documents.get(0).id;
                set.flags |= 256;
            }
            result.add(s);
            byShortName.put(shortName.toLowerCase(), s);
            Log.i(TAG, "emoji pack " + shortName + " (\"" + set.title + "\"): " + s.documents.size() + " items");
        }
        return result;
    }

    /** emoji.tile: item {@code key} of pack {@code shortName} — a 1-based number or an alt emoji. */
    static TLRPC.Document packDocument(String shortName, String key) {
        installedPacks();
        final TLRPC.TL_messages_stickerSet s;
        synchronized (PromoDemoEmoji.class) {
            s = shortName != null ? byShortName.get(shortName.toLowerCase()) : null;
        }
        if (s == null || key == null) {
            return null;
        }
        try {
            final int n = Integer.parseInt(key.trim());
            return n >= 1 && n <= s.documents.size() ? s.documents.get(n - 1) : null;
        } catch (NumberFormatException ignore) {
        }
        for (int i = 0; i < s.packs.size(); i++) {
            if (key.equals(s.packs.get(i).emoticon) && i < s.documents.size()) {
                return s.documents.get(i);
            }
        }
        return null;
    }

    private static final ArrayList<org.telegram.ui.Components.AnimatedEmojiDrawable> pinnedPackEmoji = new ArrayList<>();
    private static final org.telegram.ui.Components.AnimatedEmojiSpan.InvalidateHolder pinPackHolder = () -> { };

    /**
     * infinite_reactions (stage 3, DECISIONS 57): script command pinPackEmoji {packs: [shortName, …]} — every emoji of
     * those installed packs held attached at the reaction panel's cache type (CACHE_TYPE_ALERT_PREVIEW) from the lead,
     * so both panels open with their Fox / Duck / Frog sections drawn (the premium-sticker art decoded ~0.5 s of clip
     * time per open, blank under the ring of the fox pick). UI thread. Returns the number held.
     */
    static int pinPacks(org.json.JSONArray names) {
        final java.util.HashSet<String> wanted = new java.util.HashSet<>();
        for (int i = 0; names != null && i < names.length(); i++) {
            wanted.add(names.optString(i));
        }
        int n = 0;
        for (TLRPC.TL_messages_stickerSet s : installedPacks()) {
            if (s == null || s.set == null || (!wanted.isEmpty() && !wanted.contains(s.set.short_name))) {
                continue;
            }
            for (TLRPC.Document d : s.documents) {
                final org.telegram.ui.Components.AnimatedEmojiDrawable a = org.telegram.ui.Components.AnimatedEmojiDrawable.make(
                        org.telegram.messenger.UserConfig.selectedAccount, org.telegram.ui.Components.AnimatedEmojiDrawable.CACHE_TYPE_ALERT_PREVIEW, d);
                a.addView(pinPackHolder);
                if (!pinnedPackEmoji.contains(a)) {
                    pinnedPackEmoji.add(a);
                }
                n++;
            }
        }
        return n;
    }
}

package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.util.Log;

import org.json.JSONObject;
import org.telegram.messenger.FileLoader;
import org.telegram.tgnet.TLRPC;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.zip.GZIPInputStream;

/**
 * Message media of seeded messages (profile {@code messages[].media}), staged locally so nothing waits for a download
 * (the profile_badge clip, 2026-11-04):
 * <ul>
 * <li>{@code {"type": "voice", "path": "<ogg>", "duration": 12, "transcription": "…"}} — a voice note document
 * ({@code audio/ogg}, {@code TL_documentAttributeAudio} voice + duration + a synthetic waveform seeded by the message
 * date); {@code transcription} fills the message's custom {@code voiceTranscription} fields as a finished, opened
 * transcription (the bubble lays out expanded; offline a tap on the button would wait for the server forever).</li>
 * <li>{@code {"type": "sticker", "path": "<tgs>", "emoji": "🥳"}} — an animated sticker document (the TGS un-gzipped,
 * {@code application/x-tgsticker}, a sticker attribute with an empty set, 512×512, a 1×1 transparent PNG as its "m"
 * thumb: {@code isAnimatedStickerDocument} wants one).</li>
 * <li>{@code {"type": "file", "path": "<any>", "name": "docs.pdf", "mime": "application/pdf"}} — a document with that
 * file name.</li>
 * </ul>
 * The file is written to both {@code getPathToAttach(doc, true)} and {@code (doc, false)} (cache and files dir).
 */
final class PromoDemoMedia {
    private static final String TAG = PromoDemo.TAG;
    /**
     * Above the stories, the custom emoji and the greeting sticker documents; different on every launch: the file-path
     * database (FileLoader.getFileDatabase) outlives the demo's per-launch data and maps a document id to the path of an
     * earlier launch's (never finished) download, which getPathToAttach then returns instead of the staged file.
     */
    private static long nextId = 0x7e20_0000_0000_0000L | (java.util.concurrent.ThreadLocalRandom.current().nextLong(1L << 24)) << 16;

    private PromoDemoMedia() {}

    /** The media for a message, or null (unknown type, missing file: logged, the message stays text-only). */
    static TLRPC.MessageMedia build(PromoDemoProfile profile, JSONObject media, int date) {
        final String type = media.optString("type", "");
        if ("webpage".equals(type)) {
            return buildWebPage(profile, media, date);
        }
        final String path = media.optString("path", "");
        final File src = path.isEmpty() ? null : profile.resolve(path);
        if (src == null || !src.exists()) {
            Log.w(TAG, "media: " + type + " file missing: " + src);
            return null;
        }
        if ("photo".equals(type)) {
            return buildPhoto(src, date);
        }
        try {
            final TLRPC.TL_document d = new TLRPC.TL_document();
            d.id = nextId++;
            d.access_hash = d.id * 7919L + 17L;
            d.dc_id = 2;
            d.date = date;
            d.file_reference = new byte[0];
            byte[] data;
            switch (type) {
                case "voice": {
                    data = readAll(src);
                    d.mime_type = "audio/ogg";
                    final TLRPC.TL_documentAttributeAudio a = new TLRPC.TL_documentAttributeAudio();
                    a.voice = true;
                    a.duration = media.optInt("duration", 1);
                    a.waveform = waveform(date);
                    a.flags |= 4; // waveform present (serialized only with the flag)
                    d.attributes.add(a);
                    break;
                }
                case "sticker": {
                    final boolean webp = path.toLowerCase().endsWith(".webp");
                    data = webp ? readAll(src) : readMaybeGzip(src);
                    d.mime_type = webp ? "image/webp" : "application/x-tgsticker";
                    final TLRPC.TL_documentAttributeSticker st = new TLRPC.TL_documentAttributeSticker();
                    st.alt = media.optString("emoji", "😊");
                    // a message's sticker counts as one only with a set reference (MessageObject.isAnimatedStickerDocument
                    // without allowWithoutSet); never resolved offline (nothing taps it)
                    final TLRPC.TL_inputStickerSetShortName set = new TLRPC.TL_inputStickerSetShortName();
                    set.short_name = media.optString("set", "PromoDemoStickers");
                    st.stickerset = set;
                    d.attributes.add(st);
                    final TLRPC.TL_documentAttributeImageSize size = new TLRPC.TL_documentAttributeImageSize();
                    size.w = size.h = 512;
                    d.attributes.add(size);
                    final TLRPC.TL_documentAttributeFilename fn = new TLRPC.TL_documentAttributeFilename();
                    fn.file_name = webp ? "sticker.webp" : "sticker.tgs";
                    d.attributes.add(fn);
                    // a non-empty path thumb (the skill's convention for staged TGS; isAnimatedStickerDocument wants a thumb)
                    final TLRPC.TL_photoPathSize thumb = new TLRPC.TL_photoPathSize();
                    thumb.type = "j";
                    thumb.w = thumb.h = 512;
                    thumb.bytes = new byte[]{0, (byte) 0x80, 0x20, (byte) 0xa0};
                    d.thumbs.add(thumb);
                    break;
                }
                case "round": {
                    // voice_to_text: a round video message (an MP4 staged where the cell's inline player looks; it
                    // autoplays muted), "thumbnailPath" its first frame, "duration" seconds, "size" px (square)
                    data = readAll(src);
                    d.mime_type = "video/mp4";
                    final TLRPC.TL_documentAttributeVideo v = new TLRPC.TL_documentAttributeVideo();
                    v.round_message = true;
                    v.supports_streaming = true;
                    v.duration = media.optDouble("duration", 1);
                    v.w = v.h = media.optInt("size", 480);
                    d.attributes.add(v);
                    final File roundThumb = media.has("thumbnailPath") ? profile.resolve(media.optString("thumbnailPath")) : null;
                    if (roundThumb != null && roundThumb.exists()) {
                        final TLRPC.TL_photoSize_layer127 thumb = new TLRPC.TL_photoSize_layer127();
                        thumb.type = "m";
                        thumb.w = thumb.h = Math.min(320, v.w);
                        thumb.size = (int) roundThumb.length();
                        final TLRPC.TL_fileLocationToBeDeprecated loc = new TLRPC.TL_fileLocationToBeDeprecated();
                        loc.volume_id = -(d.id & 0x7fff_ffffL);
                        loc.local_id = 'm';
                        thumb.location = loc;
                        d.thumbs.add(thumb);
                        PromoDemoSeeder.stageSize(roundThumb, thumb);
                    }
                    break;
                }
                case "video": {
                    // faster_download: a video message (inline player, chip with duration / size); "thumbnailPath" its
                    // cover, "duration" seconds, "width" / "height" px; supports streaming
                    data = readAll(src);
                    d.mime_type = "video/mp4";
                    final TLRPC.TL_documentAttributeVideo v = new TLRPC.TL_documentAttributeVideo();
                    v.supports_streaming = true;
                    v.duration = media.optDouble("duration", 1);
                    v.w = media.optInt("width", 960);
                    v.h = media.optInt("height", 720);
                    d.attributes.add(v);
                    final TLRPC.TL_documentAttributeFilename vfn = new TLRPC.TL_documentAttributeFilename();
                    vfn.file_name = media.optString("name", "video.mp4");
                    d.attributes.add(vfn);
                    final File videoThumb = media.has("thumbnailPath") ? profile.resolve(media.optString("thumbnailPath")) : null;
                    if (videoThumb != null && videoThumb.exists()) {
                        final android.graphics.BitmapFactory.Options b = new android.graphics.BitmapFactory.Options();
                        b.inJustDecodeBounds = true;
                        android.graphics.BitmapFactory.decodeFile(videoThumb.getAbsolutePath(), b);
                        final TLRPC.TL_photoSize_layer127 thumb = new TLRPC.TL_photoSize_layer127();
                        thumb.type = "m";
                        final float k = Math.min(1f, 320f / Math.max(1, Math.max(b.outWidth, b.outHeight)));
                        thumb.w = Math.max(1, Math.round(b.outWidth * k));
                        thumb.h = Math.max(1, Math.round(b.outHeight * k));
                        thumb.size = (int) videoThumb.length();
                        final TLRPC.TL_fileLocationToBeDeprecated loc = new TLRPC.TL_fileLocationToBeDeprecated();
                        loc.volume_id = -(d.id & 0x7fff_ffffL);
                        loc.local_id = 'm';
                        thumb.location = loc;
                        d.thumbs.add(thumb);
                        PromoDemoSeeder.stageSize(videoThumb, thumb);
                    }
                    break;
                }
                case "file": {
                    data = readAll(src);
                    d.mime_type = media.optString("mime", "application/pdf");
                    final TLRPC.TL_documentAttributeFilename fn = new TLRPC.TL_documentAttributeFilename();
                    fn.file_name = media.optString("name", src.getName());
                    d.attributes.add(fn);
                    // quick_replies: "thumbnailPath" — the file bubble's cover (a JPEG thumb staged where the loader looks)
                    final File thumbSrc = media.has("thumbnailPath") ? profile.resolve(media.optString("thumbnailPath")) : null;
                    if (thumbSrc != null && thumbSrc.exists()) {
                        final android.graphics.BitmapFactory.Options b = new android.graphics.BitmapFactory.Options();
                        b.inJustDecodeBounds = true;
                        android.graphics.BitmapFactory.decodeFile(thumbSrc.getAbsolutePath(), b);
                        final TLRPC.TL_photoSize_layer127 thumb = new TLRPC.TL_photoSize_layer127();
                        thumb.type = "m";
                        final float k = Math.min(1f, 320f / Math.max(1, Math.max(b.outWidth, b.outHeight)));
                        thumb.w = Math.max(1, Math.round(b.outWidth * k));
                        thumb.h = Math.max(1, Math.round(b.outHeight * k));
                        thumb.size = (int) thumbSrc.length();
                        final TLRPC.TL_fileLocationToBeDeprecated loc = new TLRPC.TL_fileLocationToBeDeprecated();
                        loc.volume_id = -(d.id & 0x7fff_ffffL);
                        loc.local_id = 'm';
                        thumb.location = loc;
                        d.thumbs.add(thumb);
                        PromoDemoSeeder.stageSize(thumbSrc, thumb);
                    }
                    break;
                }
                default:
                    Log.w(TAG, "media: unknown type '" + type + "'");
                    return null;
            }
            // faster_download: "size" = the declared size the bubble shows (the staged data is small)
            // (round: "size" is the circle's px)
            d.size = ("file".equals(type) || "video".equals(type)) && media.has("size") ? media.optLong("size") : data.length;
            if (!d.thumbs.isEmpty()) {
                d.flags |= 1; // TL_document serializes its thumbs only with flag 0: without it the database copy has none
            }
            if (media.has("download")) {
                // faster_download: a scripted download — the data waits outside the loader's paths (the bubble shows the
                // download button) until PromoDemoDownloads copies it there along the profile's curve
                final File staged = PromoDemoDownloads.stage(d, data, media.optJSONObject("download"), type);
                final TLRPC.TL_messageMediaDocument dm = new TLRPC.TL_messageMediaDocument();
                dm.document = d;
                dm.flags |= 1;
                Log.i(TAG, "media: " + type + " " + src.getName() + " (" + data.length + " bytes, declared " + d.size + ") as document " + d.id + ", scripted download, staged at " + staged);
                return dm;
            }
            final FileLoader loader = FileLoader.getInstance(0);
            final File cached = loader.getPathToAttach(d, true);
            // the demo's cache dir survives launches and the ids are the same every launch: a partial download left by
            // an earlier launch (<name>.temp, <name>_64.pt) would be resumed and the cell would show a load that never ends
            removePartials(cached);
            write(data, cached);
            write(data, loader.getPathToAttach(d, false));
            d.localPath = cached.getAbsolutePath();
            // the per-type media dirs are not set up yet while the seeder runs (getPathToAttach falls back to the cache);
            // at display time the chat looks in the audio / documents dir — unless the file-path database names the file
            // (getPathToAttach asks it first), and an incoming message's attachPath does not survive the database
            // the entry's type must be the one getPathToAttach asks with (audio / video / document by the document's
            // attributes): a video stored as a document was never found, so a video that had not started playing
            // showed the "0 KB / 497.6 KB" download chip (no_ads stage 2, DECISIONS 53)
            final int dirType = org.telegram.messenger.MessageObject.isVoiceDocument(d) ? FileLoader.MEDIA_DIR_AUDIO
                    : org.telegram.messenger.MessageObject.isVideoDocument(d) || "round".equals(type) ? FileLoader.MEDIA_DIR_VIDEO
                    : "voice".equals(type) ? FileLoader.MEDIA_DIR_AUDIO : FileLoader.MEDIA_DIR_DOCUMENT;
            loader.getFileDatabase().putPath(d.id, d.dc_id, dirType, 0, cached.getAbsolutePath());
            final TLRPC.TL_messageMediaDocument m = new TLRPC.TL_messageMediaDocument();
            m.document = d;
            m.flags |= 1;
            if ("voice".equals(type)) {
                m.voice = true;
            }
            Log.i(TAG, "media: " + type + " " + src.getName() + " (" + data.length + " bytes) as document " + d.id
                    + ("sticker".equals(type) ? ", animated sticker " + org.telegram.messenger.MessageObject.isAnimatedStickerDocument(d, true) + "/" + org.telegram.messenger.MessageObject.isAnimatedStickerDocument(d, false) : ""));
            return m;
        } catch (Throwable e) {
            Log.e(TAG, "media " + type + " " + src, e);
            return null;
        }
    }

    /**
     * {@code {"type": "photo", "path": "<jpg>"}}: a photo message (advanced_chat_management: the chat list's "Photo"
     * preview with its thumbnail) — sizes "m" 320 and "x" 1280 as {@code TL_photoSize_layer127}, the variant that keeps its
     * file location through the database (the plain TL_photoSize does not, and the cell could not find the file), each
     * staged under its location's name in the cache and the images dir (PromoDemoSeeder.stageSize).
     */
    /**
     * peer_colors: {@code {"type": "webpage", "url", "displayUrl", "siteName", "title", "description", "imagePath"}} — a
     * link preview (an article; the picture small at the right, no force_large_media).
     */
    private static TLRPC.MessageMedia buildWebPage(PromoDemoProfile profile, JSONObject media, int date) {
        final TLRPC.TL_webPage w = new TLRPC.TL_webPage();
        w.id = nextId++;
        w.url = media.optString("url", "https://example.com");
        w.display_url = media.optString("displayUrl", w.url);
        w.type = "article";
        w.flags |= 1;
        if (media.has("siteName")) {
            w.site_name = media.optString("siteName");
            w.flags |= 2;
        }
        if (media.has("title")) {
            w.title = media.optString("title");
            w.flags |= 4;
        }
        if (media.has("description")) {
            w.description = media.optString("description");
            w.flags |= 8;
        }
        final String image = media.optString("imagePath", "");
        final File src = image.isEmpty() ? null : profile.resolve(image);
        if (src != null && src.exists()) {
            final TLRPC.MessageMedia photo = buildPhoto(src, date);
            if (photo != null && photo.photo != null) {
                w.photo = photo.photo;
                w.flags |= 16;
            }
        }
        final TLRPC.TL_messageMediaWebPage m = new TLRPC.TL_messageMediaWebPage();
        m.webpage = w;
        Log.i(TAG, "media: webpage " + w.url);
        return m;
    }

    private static TLRPC.MessageMedia buildPhoto(File src, int date) {
        try {
            final android.graphics.BitmapFactory.Options bounds = new android.graphics.BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            android.graphics.BitmapFactory.decodeFile(src.getAbsolutePath(), bounds);
            final int w = Math.max(1, bounds.outWidth), h = Math.max(1, bounds.outHeight);
            final TLRPC.TL_photo photo = new TLRPC.TL_photo();
            photo.id = nextId++;
            photo.access_hash = photo.id * 7919L + 11L;
            photo.file_reference = new byte[0];
            photo.date = date;
            photo.dc_id = 2;
            for (char type : new char[]{'m', 'x'}) {
                final TLRPC.TL_photoSize_layer127 size = new TLRPC.TL_photoSize_layer127();
                size.type = String.valueOf(type);
                final int box = type == 'm' ? 320 : 1280;
                final float k = Math.min(1f, box / (float) Math.max(w, h));
                size.w = Math.max(1, Math.round(w * k));
                size.h = Math.max(1, Math.round(h * k));
                size.size = (int) src.length();
                final TLRPC.TL_fileLocationToBeDeprecated loc = new TLRPC.TL_fileLocationToBeDeprecated();
                loc.volume_id = -(photo.id & 0x7fff_ffffL);
                loc.local_id = type;
                size.location = loc;
                photo.sizes.add(size);
                PromoDemoSeeder.stageSize(src, size);
            }
            final TLRPC.TL_messageMediaPhoto m = new TLRPC.TL_messageMediaPhoto();
            m.photo = photo;
            m.flags |= 1;
            Log.i(TAG, "media: photo " + src.getName() + " " + w + "x" + h + " as photo " + photo.id);
            return m;
        } catch (Throwable e) {
            Log.e(TAG, "media photo " + src, e);
            return null;
        }
    }

    /**
     * The staged copy's path for the message's {@code attachPath}: the chat cells take a message's media as present when
     * its attachPath exists (otherwise they look in the per-type media dir and start a download that never ends offline).
     */
    static String localPath(TLRPC.MessageMedia media) {
        if (media instanceof TLRPC.TL_messageMediaDocument && media.document != null) {
            return FileLoader.getInstance(0).getPathToAttach(media.document, true).getAbsolutePath();
        }
        return null;
    }

    /** A voice message's "transcription": a finished transcription, opened (the bubble shows it expanded). */
    static void applyTranscription(TLRPC.Message msg, JSONObject media) {
        final String text = media.optString("transcription", "");
        if (text.isEmpty()) {
            return;
        }
        msg.voiceTranscription = text;
        msg.voiceTranscriptionOpen = true;
        msg.voiceTranscriptionFinal = true;
        msg.voiceTranscriptionRated = true;
        msg.voiceTranscriptionId = 0x7e30_0000_0000_0001L + msg.id;
    }

    private static void removePartials(File finalFile) {
        final File dir = finalFile.getParentFile();
        final String name = finalFile.getName();
        final int dot = name.lastIndexOf('.');
        final String base = dot > 0 ? name.substring(0, dot) : name;
        final File[] list = dir != null ? dir.listFiles() : null;
        for (int i = 0; list != null && i < list.length; i++) {
            final String n = list[i].getName();
            if (n.startsWith(base) && !n.equals(name)) {
                //noinspection ResultOfMethodCallIgnored
                list[i].delete();
            }
        }
    }

    /** 63 five-bit samples packed little-endian (the layout MediaController/TL waveforms use), a calm speech-like shape. */
    static byte[] waveform(int seed) {
        final int n = 63;
        final byte[] out = new byte[(n * 5 + 7) / 8 + 1];
        long s = 0x9E3779B97F4A7C15L ^ seed;
        for (int i = 0; i < n; i++) {
            s ^= s << 13;
            s ^= s >>> 7;
            s ^= s << 17;
            final double envelope = 0.35 + 0.65 * Math.sin(Math.PI * (i + 0.5) / n);
            final int v = (int) Math.max(1, Math.min(31, Math.round((6 + (s >>> 40) % 26) * envelope)));
            final int bit = i * 5;
            final int b = bit / 8, shift = bit % 8;
            final int word = v << shift;
            out[b] |= (byte) (word & 0xff);
            out[b + 1] |= (byte) ((word >> 8) & 0xff);
        }
        return out;
    }

    private static TLRPC.TL_photoSize transparentThumb(long docId) throws IOException {
        final Bitmap bmp = Bitmap.createBitmap(1, 1, Bitmap.Config.ARGB_8888);
        final ByteArrayOutputStream png = new ByteArrayOutputStream();
        bmp.compress(Bitmap.CompressFormat.PNG, 100, png);
        bmp.recycle();
        final TLRPC.TL_photoSize thumb = new TLRPC.TL_photoSize();
        thumb.type = "m";
        thumb.w = thumb.h = 512;
        thumb.size = png.size();
        final TLRPC.TL_fileLocationToBeDeprecated loc = new TLRPC.TL_fileLocationToBeDeprecated();
        loc.volume_id = -docId;
        loc.local_id = 'm';
        thumb.location = loc;
        write(png.toByteArray(), FileLoader.getInstance(0).getPathToAttach(thumb, true));
        return thumb;
    }

    private static byte[] readMaybeGzip(File f) throws IOException {
        final byte[] raw = readAll(f);
        if (raw.length >= 2 && (raw[0] & 0xff) == 0x1f && (raw[1] & 0xff) == 0x8b) {
            try (InputStream in = new GZIPInputStream(new java.io.ByteArrayInputStream(raw))) {
                return readAll(in);
            }
        }
        return raw;
    }

    private static byte[] readAll(File f) throws IOException {
        try (InputStream in = new FileInputStream(f)) {
            return readAll(in);
        }
    }

    private static byte[] readAll(InputStream in) throws IOException {
        final ByteArrayOutputStream out = new ByteArrayOutputStream();
        final byte[] buf = new byte[1 << 16];
        int r;
        while ((r = in.read(buf)) > 0) {
            out.write(buf, 0, r);
        }
        return out.toByteArray();
    }

    private static void write(byte[] data, File dst) throws IOException {
        if (dst.getParentFile() != null) {
            //noinspection ResultOfMethodCallIgnored
            dst.getParentFile().mkdirs();
        }
        try (OutputStream out = new FileOutputStream(dst)) {
            out.write(data);
        }
    }
}

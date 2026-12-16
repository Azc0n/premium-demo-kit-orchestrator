package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.util.Log;

import org.telegram.messenger.FileLoader;
import org.telegram.tgnet.TLObject;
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
 * The greeting sticker of an empty chat (the away_message clip, and any chat clip that starts with the "No messages
 * here yet..." card): the profile's {@code "greetingSticker"} (a TGS file, optional {@code "greetingStickerEmoji"},
 * default 👋) staged as an animated sticker document where the loader looks for it, answered to
 * {@code messages.getStickers} for the greeting emoticon (👋⭐, {@code MediaDataController.TYPE_GREETINGS}) and handed
 * to {@code ChatActivity.setPreloadedSticker} by the script runner when it opens a seeded chat without messages
 * ({@code ChatActivity} builds the greeting card only with a preloaded sticker; offline the request is never answered,
 * so without this an empty chat shows the small "No messages here yet..." pill). Demo-only.
 */
public final class PromoDemoAway {

    private static final String TAG = PromoDemo.TAG;
    /** Above the seeder's story documents and the custom emoji range. */
    private static final long DOC_ID = 0x7e10_0000_0000_0001L;

    private static File source;
    private static String emoji;
    private static TLRPC.Document sticker;

    private PromoDemoAway() {}

    static void prepare(PromoDemoProfile profile) {
        sticker = null;
        source = null;
        emoji = "👋";
        if (profile == null || profile.raw == null) {
            return;
        }
        final String path = profile.raw.optString("greetingSticker", null);
        if (path == null || path.isEmpty()) {
            return;
        }
        source = profile.resolve(path);
        emoji = profile.raw.optString("greetingStickerEmoji", emoji);
    }

    /**
     * After the seeder: the TGS (gzipped or plain) written un-gzipped under the document's file name in the cache and
     * the files dir (ImageLoader reads either), a 1x1 transparent PNG as its "m" thumb (an animated sticker document
     * needs a thumb; nothing is visible before the first Lottie frame).
     */
    static void stage() {
        if (source == null) {
            return;
        }
        if (!source.exists()) {
            Log.w(TAG, "greetingSticker missing: " + source);
            return;
        }
        try {
            final byte[] json = readMaybeGzip(source);
            final TLRPC.TL_document d = new TLRPC.TL_document();
            d.id = DOC_ID;
            d.access_hash = DOC_ID * 7919L + 17L;
            d.dc_id = 2;
            d.date = (int) (System.currentTimeMillis() / 1000);
            d.mime_type = "application/x-tgsticker";
            d.size = json.length;
            d.file_reference = new byte[0];
            final TLRPC.TL_documentAttributeSticker st = new TLRPC.TL_documentAttributeSticker();
            st.alt = emoji;
            st.stickerset = new TLRPC.TL_inputStickerSetEmpty();
            d.attributes.add(st);
            final TLRPC.TL_documentAttributeImageSize size = new TLRPC.TL_documentAttributeImageSize();
            size.w = size.h = 512;
            d.attributes.add(size);
            final TLRPC.TL_documentAttributeFilename name = new TLRPC.TL_documentAttributeFilename();
            name.file_name = "greeting.tgs";
            d.attributes.add(name);
            final Bitmap bmp = Bitmap.createBitmap(1, 1, Bitmap.Config.ARGB_8888);
            final ByteArrayOutputStream png = new ByteArrayOutputStream();
            bmp.compress(Bitmap.CompressFormat.PNG, 100, png);
            bmp.recycle();
            final TLRPC.TL_photoSize thumb = new TLRPC.TL_photoSize();
            thumb.type = "m";
            thumb.w = thumb.h = 512;
            thumb.size = png.size();
            final TLRPC.TL_fileLocationToBeDeprecated loc = new TLRPC.TL_fileLocationToBeDeprecated();
            loc.volume_id = -DOC_ID;
            loc.local_id = 'g';
            thumb.location = loc;
            d.thumbs.add(thumb);
            final FileLoader loader = FileLoader.getInstance(0);
            write(json, loader.getPathToAttach(d, true));
            write(json, loader.getPathToAttach(d, false));
            write(png.toByteArray(), loader.getPathToAttach(thumb, true));
            sticker = d;
            Log.i(TAG, "greeting sticker: " + source.getName() + " (" + json.length + " bytes) as document " + d.id + " at " + loader.getPathToAttach(d, true));
        } catch (Throwable e) {
            Log.e(TAG, "greetingSticker " + source, e);
            sticker = null;
        }
    }

    /** The staged greeting sticker (null = none in the profile). */
    public static TLRPC.Document greetingSticker() {
        return sticker;
    }

    /** messages.getStickers for the greeting emoticon (👋⭐): the one staged sticker; null = not ours. */
    static TLObject respond(TLObject req) {
        if (sticker == null || !(req instanceof TLRPC.TL_messages_getStickers)) {
            return null;
        }
        final TLRPC.TL_messages_getStickers r = (TLRPC.TL_messages_getStickers) req;
        if (r.emoticon == null || !r.emoticon.startsWith("👋")) {
            return null;
        }
        final TLRPC.TL_messages_stickers res = new TLRPC.TL_messages_stickers();
        res.hash = 1;
        res.stickers.add(sticker);
        return res;
    }

    private static byte[] readMaybeGzip(File f) throws IOException {
        final byte[] raw;
        try (InputStream in = new FileInputStream(f)) {
            raw = readAll(in);
        }
        if (raw.length >= 2 && (raw[0] & 0xff) == 0x1f && (raw[1] & 0xff) == 0x8b) {
            try (InputStream in = new GZIPInputStream(new java.io.ByteArrayInputStream(raw))) {
                return readAll(in);
            }
        }
        return raw;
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

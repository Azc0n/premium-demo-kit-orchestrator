package org.telegram.messenger.promodemo;

import android.text.TextUtils;
import android.util.Log;
import android.view.View;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MediaController;
import org.telegram.tgnet.tl.TL_iv;
import org.telegram.ui.Components.MarkdownParser;
import org.telegram.ui.LaunchActivity;
import org.telegram.ui.iv.RichEditor;

import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * The rich_formatting clip (pipeline/clips/rich_formatting): profile {@code "richFormatting": {"article": "article.md"}}
 * turns the demo editor on. The article is split into blank-line separated chunks: an image line ({@code ![](path)})
 * is a photo block (the local file, shown as uploaded), every other chunk is parsed by {@link MarkdownParser}; block n
 * is chunk n, as on iOS. The editor's bottom panel sits on the script's crop line (usefulHeight); nothing uploads; the
 * armed photo replaces the attach sheet, the armed table the empty 2×2 one. Commands: {@code richEditorArmPhoto
 * {block}}, {@code richEditorArmTable {block}}, {@code richEditorFocus {caret: titleEnd|end}}, {@code richEditorInsert
 * {blocks: [n…] | from: n}} (appended at the end), {@code richEditorSend} (the send swallowed: the editor closes, the
 * composer is empty). Targets: {@code composer.expand}, {@code editor.toolbar:<text|list|table|attach|emoji>},
 * {@code editor.send}; scroll target {@code editor.document} (params.toEnd).
 */
public final class PromoDemoRichEditor {

    private static final String TAG = PromoDemo.TAG;
    private static final Pattern IMAGE = Pattern.compile("^!\\[[^\\]]*\\]\\(([^)]+)\\)\\s*$");

    private static MediaController.PhotoEntry armedPhoto;
    private static TL_iv.PageBlock armedTable;
    private static List<TL_iv.PageBlock> blocks;
    private static List<String> photos;

    private PromoDemoRichEditor() {
    }

    private static JSONObject config() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null ? p.raw.optJSONObject("richFormatting") : null;
    }

    public static boolean isActive() {
        return config() != null;
    }

    /** The editor's bottom inset: the screen below the crop line (the script's usefulHeight), else the system's. */
    public static int bottomInset(int bars) {
        if (!isActive()) {
            return bars;
        }
        final int useful = PromoDemoScript.usefulHeightPx();
        final View decor = LaunchActivity.instance != null ? LaunchActivity.instance.getWindow().getDecorView() : null;
        if (useful <= 0 || decor == null || decor.getHeight() <= useful) {
            return bars;
        }
        return Math.max(bars, decor.getHeight() - useful);
    }

    public static MediaController.PhotoEntry takePhoto() {
        final MediaController.PhotoEntry e = armedPhoto;
        armedPhoto = null;
        return e;
    }

    public static TL_iv.PageBlock takeTable() {
        final TL_iv.PageBlock t = armedTable;
        armedTable = null;
        return t;
    }

    private static synchronized void load() {
        if (blocks != null) {
            return;
        }
        blocks = new ArrayList<>();
        photos = new ArrayList<>();
        final JSONObject cfg = config();
        final PromoDemoProfile p = PromoDemo.getProfile();
        if (cfg == null || p == null) {
            return;
        }
        final File file = p.resolve(cfg.optString("article", "article.md"));
        try {
            final byte[] bytes = new byte[(int) file.length()];
            try (InputStream in = new FileInputStream(file)) {
                int off = 0, r;
                while (off < bytes.length && (r = in.read(bytes, off, bytes.length - off)) > 0) {
                    off += r;
                }
            }
            final String text = new String(bytes, StandardCharsets.UTF_8);
            for (String chunk : text.split("\\n\\s*\\n")) {
                final String c = chunk.trim();
                if (c.isEmpty()) {
                    continue;
                }
                final Matcher m = IMAGE.matcher(c);
                if (m.matches()) {
                    final File img = p.resolve(m.group(1));
                    blocks.add(new TL_iv.pageBlockPhoto());
                    photos.add(img.getAbsolutePath());
                    continue;
                }
                final ArrayList<TL_iv.PageBlock> parsed = new ArrayList<>();
                MarkdownParser.parse(c, parsed);
                if (parsed.isEmpty()) {
                    continue;
                }
                // a chunk is one block of the timeline (a list or a table parses to one block)
                blocks.add(parsed.get(0));
                photos.add(null);
            }
        } catch (Exception e) {
            Log.e(TAG, "richFormatting: article " + file, e);
        }
        final StringBuilder sb = new StringBuilder();
        for (int i = 0; i < blocks.size(); i++) {
            sb.append(i).append('=').append(blocks.get(i).getClass().getSimpleName()).append(' ');
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "richFormatting", "blocks", sb.toString().trim()));
    }

    private static MediaController.PhotoEntry entry(String path) {
        final android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        android.graphics.BitmapFactory.decodeFile(path, o);
        final MediaController.PhotoEntry e = new MediaController.PhotoEntry(0, (int) (System.currentTimeMillis() % 100000), 0, path, 0, false, o.outWidth, o.outHeight, 0);
        return e;
    }

    private static RichEditor editor() {
        return RichEditor.promoDemoCurrent != null ? RichEditor.promoDemoCurrent.get() : null;
    }

    static void command(String name, JSONObject params) {
        load();
        switch (name) {
            case "richEditorArmPhoto": {
                final int n = params != null ? params.optInt("block", 2) : 2;
                final String path = n >= 0 && n < photos.size() ? photos.get(n) : null;
                armedPhoto = path != null ? entry(path) : null;
                PromoDemoScript.log(PromoDemoScript.obj("event", name, "block", n, "path", path));
                break;
            }
            case "richEditorArmTable": {
                final int n = params != null ? params.optInt("block", 6) : 6;
                armedTable = n >= 0 && n < blocks.size() ? blocks.get(n) : null;
                PromoDemoScript.log(PromoDemoScript.obj("event", name, "block", n, "table", armedTable != null ? armedTable.getClass().getSimpleName() : null));
                break;
            }
            case "richEditorFocus": {
                final String where = params != null ? params.optString("caret", "end") : "end";
                AndroidUtilities.runOnUIThread(() -> {
                    final RichEditor e = editor();
                    if (e != null && e.promoDemoListView() != null) {
                        e.promoDemoListView().promoDemoFocus(where);
                    }
                });
                PromoDemoScript.log(PromoDemoScript.obj("event", name, "caret", where));
                break;
            }
            case "richEditorInsert": {
                final ArrayList<TL_iv.PageBlock> list = new ArrayList<>();
                final ArrayList<String> paths = new ArrayList<>();
                final JSONArray which = params != null ? params.optJSONArray("blocks") : null;
                if (which != null) {
                    for (int i = 0; i < which.length(); i++) {
                        final int n = which.optInt(i, -1);
                        if (n >= 0 && n < blocks.size()) {
                            list.add(blocks.get(n));
                            paths.add(photos.get(n));
                        }
                    }
                } else {
                    final int from = params != null ? params.optInt("from", blocks.size()) : blocks.size();
                    for (int n = Math.max(0, from); n < blocks.size(); n++) {
                        list.add(blocks.get(n));
                        paths.add(photos.get(n));
                    }
                }
                AndroidUtilities.runOnUIThread(() -> {
                    final RichEditor e = editor();
                    if (e != null && e.promoDemoListView() != null) {
                        e.promoDemoListView().promoDemoAppend(list, paths);
                    }
                });
                PromoDemoScript.log(PromoDemoScript.obj("event", name, "count", list.size()));
                break;
            }
            case "richEditorSend":
                AndroidUtilities.runOnUIThread(() -> {
                    final RichEditor e = editor();
                    if (e != null) {
                        e.promoDemoSwallowSend();
                    }
                });
                PromoDemoScript.log(PromoDemoScript.obj("event", name));
                break;
        }
    }

    /** Targets of the editor family: toolbar:<key>, send. */
    static View target(String element, String label) {
        final RichEditor e = editor();
        if (e == null) {
            return null;
        }
        if ("toolbar".equals(element) && !TextUtils.isEmpty(label)) {
            return e.promoDemoToolbarButton(label);
        }
        if ("send".equals(element)) {
            return e.promoDemoSendButton();
        }
        return null;
    }

    static androidx.recyclerview.widget.RecyclerView document() {
        final RichEditor e = editor();
        return e != null ? e.promoDemoListView() : null;
    }
}

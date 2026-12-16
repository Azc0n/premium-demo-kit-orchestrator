package org.telegram.messenger.promodemo;

import android.graphics.Color;
import android.graphics.RectF;
import android.util.Log;
import android.view.View;

import androidx.core.graphics.ColorUtils;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Cells.DialogCell;
import org.telegram.ui.Components.FilterTabsView;
import org.telegram.ui.Components.RecyclerListView;
import org.telegram.ui.DialogsActivity;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Folder tags (the Premium "folder_tags" clip): the profile's folders answered as the server's dialog filters, the
 * self emoji status, two demo tweaks of the chat list (the folder-tab unread counters hidden, the row pills capped
 * at N + "+rest" as on iOS, the "+N" pill grey), the live geometry of the tab labels and the pills (logged for the
 * finishing pipeline and the iOS twin), and the state of the "spotlight" effect (PromoDemoEffects: the highlighted
 * tab label's scale and colour, the matching pills' scale). Everything is behind PromoDemo.isEnabled() and the
 * profile keys; without them the app is untouched.
 *
 * Profile keys: {@code "folders": [{"title", "color" (0..6 = red, orange, violet, green, cyan, blue, pink; -1 =
 * none), "chats": [seeded names]}]} (answered to messages.getDialogFilters after the dialogs are seeded, ids 2, 3,
 * …, in this order, behind a dialogFilterDefault), {@code "folderTags": true} (tags_enabled of that answer and the
 * mainconfig "folderTags" preference), {@code "me": {"emojiStatus": "<customEmoji name>", "emojiStatusAlt": "🍰"}},
 * {@code "hideFolderTabCounters": true}, {@code "dialogTagsMaxVisible": 3} (0 = the app's own fit-as-many).
 */
public final class PromoDemoFolderTags {

    private static final String TAG = PromoDemo.TAG;

    static final class Folder {
        String title;
        int color = -1;
        boolean groups, channels, bots;
        final List<String> chats = new ArrayList<>();
    }

    private static final List<Folder> folders = new ArrayList<>();
    private static boolean tagsEnabled;
    private static boolean hideCounters;
    private static int maxPills;

    private PromoDemoFolderTags() {}

    // ---------------------------------------------------------------- profile

    /** Called from {@link PromoDemo#installIfRequested}. */
    static void prepare(PromoDemoProfile profile) {
        folders.clear();
        tagsEnabled = false;
        hideCounters = false;
        maxPills = 0;
        if (profile == null || profile.raw == null) {
            return;
        }
        final JSONArray arr = profile.raw.optJSONArray("folders");
        for (int i = 0; arr != null && i < arr.length(); i++) {
            final JSONObject o = arr.optJSONObject(i);
            if (o == null || !o.has("title")) {
                continue;
            }
            final Folder f = new Folder();
            f.title = o.optString("title");
            f.color = o.optInt("color", -1);
            f.groups = o.optBoolean("groups", false);
            f.channels = o.optBoolean("channels", false);
            f.bots = o.optBoolean("bots", false);
            final JSONArray chats = o.optJSONArray("chats");
            for (int j = 0; chats != null && j < chats.length(); j++) {
                f.chats.add(chats.optString(j));
            }
            folders.add(f);
        }
        tagsEnabled = profile.raw.optBoolean("folderTags", false);
        hideCounters = profile.raw.optBoolean("hideFolderTabCounters", false);
        maxPills = profile.raw.optInt("dialogTagsMaxVisible", 0);
        if (!folders.isEmpty()) {
            Log.i(TAG, "folders: " + folders.size() + " from the profile, tags " + tagsEnabled + ", counters hidden " + hideCounters + ", pills capped at " + maxPills);
        }
    }

    public static boolean hasFolders() {
        return PromoDemo.isEnabled() && !folders.isEmpty();
    }

    /** The profile's "folderTags" (written to mainconfig before start-up, answered as tags_enabled). */
    static boolean tagsEnabled() {
        return tagsEnabled;
    }

    /** Demo tweak (DialogsActivity.getTabCounter): no unread counters on the folder tabs. */
    public static boolean hideTabCounters() {
        return PromoDemo.isEnabled() && hideCounters;
    }

    /** Demo tweak (DialogCellTags.draw): at most this many pills, then "+N" (0 = the app's own fit-as-many). */
    public static int maxVisiblePills() {
        return PromoDemo.isEnabled() ? maxPills : 0;
    }

    /** Demo tweak (DialogCellTags.Tag.asMore): the "+N" pill in the grey of the row time (iOS), not blue. */
    public static boolean greyMorePill() {
        return PromoDemo.isEnabled() && maxPills > 0;
    }

    // ---------------------------------------------------------------- the server's answer

    /**
     * Called from {@link PromoDemo#handleRequest}: messages.getDialogFilters answered with the profile's folders once the
     * seeder has stored the users and dialogs (the answer's peers are read back from the database; a request that comes
     * earlier is swallowed, and the seeder asks with loadRemoteFilters(true) once it is done and the database's own
     * filter load has run: PromoDemoSeeder.requestFoldersAfterLocalFilters). Null = not ours.
     */
    static TLObject respond(TLObject req) {
        if (!(req instanceof TLRPC.TL_messages_getDialogFilters) || !hasFolders()) {
            return null;
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (seeder == null || !seeder.isSeeded()) {
            Log.i(TAG, "folders: getDialogFilters before the seed, swallowed (asked again after seeding)");
            return null;
        }
        final TLRPC.TL_messages_dialogFilters res = new TLRPC.TL_messages_dialogFilters();
        res.tags_enabled = tagsEnabled;
        res.filters.add(new TLRPC.TL_dialogFilterDefault()); // the All Chats tab; a filter the answer omits is deleted
        int id = 2;
        for (Folder f : folders) {
            final TLRPC.TL_dialogFilter df = new TLRPC.TL_dialogFilter();
            df.id = id++;
            df.title = new TLRPC.TL_textWithEntities();
            df.title.text = f.title;
            if (f.color >= 0) {
                df.color = f.color;
                df.flags |= TLObject.FLAG_27;
            }
            // "groups" / "channels" / "bots": the folder's chat types (profile_badge: Groups · Channels · Bots)
            df.groups = f.groups;
            df.broadcasts = f.channels;
            df.bots = f.bots;
            for (String name : f.chats) {
                final TLRPC.InputPeer peer = seeder.inputPeer(name);
                if (peer != null) {
                    df.include_peers.add(peer);
                } else {
                    Log.w(TAG, "folders: '" + f.title + "' names an unknown chat '" + name + "'");
                }
            }
            res.filters.add(df);
        }
        Log.i(TAG, "folders: answering getDialogFilters with " + folders.size() + " folders (tags_enabled " + tagsEnabled + ")");
        return res;
    }

    // ---------------------------------------------------------------- the spotlight state (read by the views)

    private static int activeTab = -1;
    private static int activeFilter = -1;
    private static int activeColor;
    private static float activeLabelScale = 1f, activePillScale = 1f, activeProgress;

    /** On the UI thread: the highlighted tab (index in dialogFilters), its filter id and colour, the peak scales, the progress 0..1. */
    static void setSpotlight(int tab, int filter, int color, float labelScale, float pillScale, float progress) {
        activeTab = tab;
        activeFilter = filter;
        activeColor = color;
        activeLabelScale = labelScale;
        activePillScale = pillScale;
        activeProgress = progress;
    }

    static void clearSpotlight() {
        activeTab = -1;
        activeFilter = -1;
        activeProgress = 0;
    }

    static float ease(double p) {
        p = Math.max(0, Math.min(1, p));
        return (float) (0.5 - 0.5 * Math.cos(Math.PI * p));
    }

    /** FilterTabsView.TabView.onDraw: the label's scale about its centre (1 = untouched). */
    public static float labelScale(int tabId) {
        return PromoDemo.isEnabled() && tabId == activeTab && activeProgress > 0 ? 1f + (activeLabelScale - 1f) * activeProgress : 1f;
    }

    /** FilterTabsView.TabView.onDraw: the label's colour (the paint's own when the tab is not highlighted). */
    public static int labelColor(int tabId, int base) {
        return PromoDemo.isEnabled() && tabId == activeTab && activeProgress > 0 ? ColorUtils.blendARGB(base, activeColor, activeProgress) : base;
    }

    /** DialogCellTags.Tag.draw: the pill's scale about its centre (1 = untouched). */
    public static float pillScale(int filterId) {
        return PromoDemo.isEnabled() && filterId == activeFilter && activeProgress > 0 ? 1f + (activePillScale - 1f) * activeProgress : 1f;
    }

    static int activeTab() {
        return activeTab;
    }

    static int activeFilter() {
        return activeFilter;
    }

    // ---------------------------------------------------------------- live geometry (UI thread)

    /** A tab label or a pill on screen: window px rect, dp rect, names. */
    static final class Item {
        String name;      // "chatList.folderTab:Orders" / "chatList.row:Sister.tag:ORDERS"
        String title;     // the folder name as shown / the row title
        int tab = -1;     // tab index (tabs) / -1
        int filter = -1;  // dialog filter id (pills; -1 = the "+N" pill)
        boolean selected; // the selected tab
        int color = -1;   // folder colour index
        final RectF px = new RectF();

        JSONObject json() {
            final JSONObject o = PromoDemoScript.obj("name", name, "title", title);
            if (tab >= 0) PromoDemoScript.put(o, "tab", tab);
            if (filter >= 0 || name != null && name.endsWith(":+")) PromoDemoScript.put(o, "filter", filter);
            if (selected) PromoDemoScript.put(o, "selected", true);
            if (color >= 0) {
                PromoDemoScript.put(o, "color", color);
                PromoDemoScript.put(o, "colour", hex(Theme.getColor(Theme.keys_avatar_nameInMessage[color % Theme.keys_avatar_nameInMessage.length])));
            }
            PromoDemoScript.put(o, "rect", dpRect(px));
            PromoDemoScript.put(o, "px", pxRect(px));
            return o;
        }
    }

    static String hex(int color) {
        return String.format(Locale.US, "#%06X", color & 0xFFFFFF);
    }

    static JSONArray dpRect(RectF r) {
        final JSONArray a = new JSONArray();
        final float d = AndroidUtilities.density;
        a.put((Object) round1(r.left / d)).put((Object) round1(r.top / d)).put((Object) round1(r.width() / d)).put((Object) round1(r.height() / d));
        return a;
    }

    static JSONArray pxRect(RectF r) {
        final JSONArray a = new JSONArray();
        a.put(Math.round(r.left)).put(Math.round(r.top)).put(Math.round(r.width())).put(Math.round(r.height()));
        return a;
    }

    private static double round1(float v) {
        return Math.round(v * 10) / 10.0;
    }

    static DialogsActivity dialogs() {
        return PromoDemoTargets.dialogs();
    }

    /** Every folder tab on screen with its label rect (window px), in strip order. */
    static List<Item> tabLabels() {
        final List<Item> out = new ArrayList<>();
        final DialogsActivity d = dialogs();
        final FilterTabsView tabs = d != null ? d.promoDemoFilterTabsView() : null;
        if (tabs == null || tabs.getListView() == null) {
            return out;
        }
        final RecyclerListView list = tabs.getListView();
        final int selected = tabs.getCurrentTabId();
        final ArrayList<MessagesController.DialogFilter> filters = MessagesController.getInstance(UserConfig.selectedAccount).getDialogFilters();
        for (int i = 0; i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (!(child instanceof FilterTabsView.TabView)) {
                continue;
            }
            final FilterTabsView.TabView tv = (FilterTabsView.TabView) child;
            final FilterTabsView.Tab tab = tv.promoDemoTab();
            final RectF r = tv.promoDemoTitleRect();
            if (tab == null || r == null) {
                continue;
            }
            final int[] loc = new int[2];
            tv.getLocationInWindow(loc);
            final Item it = new Item();
            it.tab = tab.id;
            it.title = tab.isDefault ? LocaleController.getString(R.string.FilterAllChats) : String.valueOf(tab.title);
            it.name = "chatList.folderTab:" + it.title;
            it.selected = tab.id == selected;
            if (tab.id >= 0 && tab.id < filters.size()) {
                it.filter = filters.get(tab.id).id;
                it.color = filters.get(tab.id).color;
            }
            it.px.set(loc[0] + r.left, loc[1] + r.top, loc[0] + r.right, loc[1] + r.bottom);
            out.add(it);
        }
        return out;
    }

    /** Every tag pill on screen with its rect (window px), row by row. */
    static List<Item> pills() {
        final List<Item> out = new ArrayList<>();
        final DialogsActivity d = dialogs();
        final RecyclerListView list = d != null ? d.promoDemoListView() : null;
        if (list == null) {
            return out;
        }
        final MessagesController mc = MessagesController.getInstance(UserConfig.selectedAccount);
        for (int i = 0; i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (!(child instanceof DialogCell) || !PromoDemoTargets.visible(child)) {
                continue;
            }
            final DialogCell cell = (DialogCell) child;
            final List<float[]> rects = new ArrayList<>();
            cell.promoDemoTagRects(rects);
            if (rects.isEmpty()) {
                continue;
            }
            final int[] loc = new int[2];
            cell.getLocationInWindow(loc);
            final String row = PromoDemoTargets.dialogTitle(cell);
            for (float[] r : rects) {
                final Item it = new Item();
                it.filter = (int) r[4];
                final MessagesController.DialogFilter f = it.filter >= 0 ? mc.dialogFiltersById.get(it.filter) : null;
                it.title = f != null ? f.name : "+";
                it.color = f != null ? f.color : -1;
                it.name = "chatList.row:" + row + ".tag:" + (f != null ? f.name.toUpperCase() : "+");
                it.px.set(loc[0] + r[0], loc[1] + r[1], loc[0] + r[2], loc[1] + r[3]);
                out.add(it);
            }
        }
        return out;
    }

    /** For the logGeometry command: the tabs and the pills of the chat list, when it is on screen. */
    static JSONObject geometry() {
        final List<Item> tabs = tabLabels();
        final List<Item> pills = pills();
        if (tabs.isEmpty() && pills.isEmpty()) {
            return null;
        }
        final JSONObject o = new JSONObject();
        final JSONArray t = new JSONArray(), p = new JSONArray();
        for (Item it : tabs) t.put(it.json());
        for (Item it : pills) p.put(it.json());
        PromoDemoScript.put(o, "statusBar", dpRect(new RectF(0, 0, AndroidUtilities.displaySize.x, AndroidUtilities.statusBarHeight)));
        PromoDemoScript.put(o, "tabs", t);
        PromoDemoScript.put(o, "pills", p);
        return o;
    }

    /**
     * The dim effect's holes from its "keep" list: {@code statusBar}, {@code chatList.folderTab:<name>|*|inactive} or
     * {@code chatList.folderTab[<index>]}, {@code chatList.row:*.tag:*} / {@code chatList.tags} (every pill, "+N"
     * included), {@code chatList.row:<title>.tag:*}. Label holes are sized for a label grown by labelScale, pill
     * holes for a pill grown by pillScale (both plus a 2 dp margin); every hole is logged.
     */
    static List<RectF> holes(JSONArray keep, float labelScale, float pillScale, JSONArray log) {
        final List<RectF> out = new ArrayList<>();
        if (keep == null) {
            return out;
        }
        List<Item> tabs = null, pills = null;
        final float margin = AndroidUtilities.dpf2(2);
        for (int i = 0; i < keep.length(); i++) {
            final String k = keep.optString(i, "");
            if ("statusBar".equals(k)) {
                final RectF r = new RectF(0, 0, AndroidUtilities.displaySize.x, AndroidUtilities.statusBarHeight);
                out.add(r);
                log.put(PromoDemoScript.obj("name", k, "rect", dpRect(r), "px", pxRect(r)));
            } else if (k.startsWith("chatList.folderTab")) {
                if (tabs == null) tabs = tabLabels();
                final String sel = k.substring("chatList.folderTab".length());
                for (Item it : tabs) {
                    final boolean match;
                    if (sel.startsWith("[")) {
                        match = it.tab == Integer.parseInt(sel.substring(1, sel.length() - 1).trim());
                    } else {
                        final String label = sel.startsWith(":") ? sel.substring(1) : "*";
                        match = "*".equals(label) || "inactive".equals(label) && !it.selected || PromoDemoTargets.same(it.title, label);
                    }
                    if (!match) continue;
                    final RectF r = new RectF(it.px);
                    r.inset(-(r.width() * (labelScale - 1f) / 2f + margin), -(r.height() * (labelScale - 1f) / 2f + margin));
                    out.add(r);
                    final JSONObject o = it.json();
                    PromoDemoScript.put(o, "hole", dpRect(r));
                    log.put(o);
                }
            } else if (k.startsWith("chatList.row") || "chatList.tags".equals(k)) {
                if (pills == null) pills = pills();
                String row = "*";
                if (k.startsWith("chatList.row:")) {
                    final int dot = k.indexOf(".tag");
                    row = dot > 0 ? k.substring("chatList.row:".length(), dot) : "*";
                }
                for (Item it : pills) {
                    if (!"*".equals(row) && !it.name.startsWith("chatList.row:" + row + ".")) continue;
                    final RectF r = new RectF(it.px);
                    r.inset(-(r.width() * (pillScale - 1f) / 2f + margin), -(r.height() * (pillScale - 1f) / 2f + margin));
                    out.add(r);
                    final JSONObject o = it.json();
                    PromoDemoScript.put(o, "hole", dpRect(r));
                    log.put(o);
                }
            } else {
                throw new PromoDemoTargets.NotFound("dim: unknown keep entry '" + k + "' (statusBar, chatList.folderTab:<name>|*|inactive, chatList.folderTab[i], chatList.row:<title>.tag:*, chatList.tags)");
            }
        }
        return out;
    }

    /** The spotlight's folder: by tab index ("folderIndex"), else by name ("folder"), on the tabs on screen. */
    static final class Target {
        Item label;
        final List<Item> pills = new ArrayList<>();
        int color;
    }

    static Target resolveFolder(String name, int index) {
        final List<Item> tabs = tabLabels();
        if (tabs.isEmpty()) {
            throw new PromoDemoTargets.NotFound("spotlight: no folder tabs on screen (" + PromoDemoTargets.screen() + ")");
        }
        final Target t = new Target();
        final ArrayList<String> seen = new ArrayList<>();
        for (Item it : tabs) {
            seen.add(it.tab + ":" + it.title);
            if (index >= 0 ? it.tab == index : PromoDemoTargets.same(it.title, name)) {
                t.label = it;
                break;
            }
        }
        if (t.label == null) {
            throw new PromoDemoTargets.NotFound("spotlight: no folder tab " + (index >= 0 ? "[" + index + "]" : "'" + name + "'") + "; tabs: " + seen);
        }
        if (t.label.filter < 0) {
            throw new PromoDemoTargets.NotFound("spotlight: tab '" + t.label.title + "' has no dialog filter");
        }
        for (Item p : pills()) {
            if (p.filter == t.label.filter) {
                t.pills.add(p);
            }
        }
        t.color = t.label.color >= 0 ? Theme.getColor(Theme.keys_avatar_nameInMessage[t.label.color % Theme.keys_avatar_nameInMessage.length]) : Color.BLACK;
        return t;
    }

    /** Redraws the highlighted tab and every row carrying its pill (the views read the state in their onDraw). */
    static void invalidateSpotlight() {
        final DialogsActivity d = dialogs();
        if (d == null) {
            return;
        }
        final FilterTabsView tabs = d.promoDemoFilterTabsView();
        if (tabs != null && tabs.getListView() != null) {
            final RecyclerListView list = tabs.getListView();
            for (int i = 0; i < list.getChildCount(); i++) {
                final View child = list.getChildAt(i);
                if (child instanceof FilterTabsView.TabView) {
                    final FilterTabsView.Tab tab = ((FilterTabsView.TabView) child).promoDemoTab();
                    if (tab != null && tab.id == activeTab) {
                        child.invalidate();
                    }
                }
            }
        }
        final RecyclerListView list = d.promoDemoListView();
        if (list != null) {
            for (int i = 0; i < list.getChildCount(); i++) {
                final View child = list.getChildAt(i);
                if (child instanceof DialogCell && ((DialogCell) child).promoDemoHasTag(activeFilter)) {
                    child.invalidate();
                }
            }
        }
    }
}

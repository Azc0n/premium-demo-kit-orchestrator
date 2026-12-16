"""Enable the existing Android collection pager for selected offline peers."""
from pathlib import Path
import sys


def patch(root):
    src=Path(root)/'TMessagesProj/src/main/java/org/telegram/messenger/promodemo/PromoDemoGifts.java'
    text=src.read_text()
    if 'gift.collection:' in text:return
    def change(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError(old)
        text=text.replace(old,new)
    change('getStarGiftCollections (none)','getStarGiftCollections (profile.giftCollections)')
    change('    private static long peerOf(','''    private static JSONArray gallery(long id) {
        for (PromoDemoProfile.Peer p : PromoDemo.getProfile().peers) {
            if (p.raw != null && p.raw.has("giftCollections") && contact(p.displayName()) == id) {
                return p.raw.optJSONArray("giftCollections");
            }
        }
        return null;
    }

    private static long peerOf(''')
    change('        peerGifts.put(userId, list);','''        final JSONArray pages = gallery(userId);
        for (int i = 0; pages != null && i < pages.length(); i++) {
            final JSONArray indices = pages.optJSONObject(i).optJSONArray("items");
            for (int j = 0; indices != null && j < indices.length(); j++) {
                int index = indices.optInt(j, -1);
                if (index < 0 || index >= list.size()) continue;
                TL_stars.SavedStarGift s = list.get(index);
                s.flags |= 1 << 15;
                s.collection_id.add(i + 1);
            }
        }
        peerGifts.put(userId, list);''')
    change('            for (TL_stars.SavedStarGift s : all) {','''            for (TL_stars.SavedStarGift s : all) {
                if (r.collection_id > 0 && !s.collection_id.contains(r.collection_id)) continue;''')
    change('            return new TL_stars.TL_starGiftCollections();','''            TL_stars.TL_starGiftCollections res = new TL_stars.TL_starGiftCollections();
            final long id = peerOf(((TL_stars.getStarGiftCollections) req).peer);
            final JSONArray pages = gallery(id);
            for (int i = 0; pages != null && i < pages.length(); i++) {
                final JSONObject source = pages.optJSONObject(i);
                TL_stars.TL_starGiftCollection page = new TL_stars.TL_starGiftCollection();
                page.title = source.optString("title");
                page.collection_id = i + 1;
                page.gifts_count = source.optJSONArray("items").length();
                page.hash = 0x8710 + i;
                if (source.has("icon")) {
                    page.icon = doc(source.optString("icon"), "🎁");
                    if (page.icon != null) page.flags |= 1;
                }
                res.collections.add(page);
            }
            return res;''')
    change('                    args.putBoolean("open_gifts", true);','''                    args.putBoolean("open_gifts", true);
                    if (params != null) args.putInt("open_gifts_collection", params.optInt("collection", 0));''')
    change('        if (!"item".equals(element) || label == null) {','''        // gift.collection:<id> targets the visible native tab, so that the
        // tap is dispatched through the pager's ordinary input events.
        if ("collection".equals(element) && label != null) {
            int id = Integer.parseInt(label);
            for (android.view.View root : PromoDemoWindows.roots()) {
                final java.util.List<android.view.View> panels = new ArrayList<>();
                PromoDemoTargets.collect(root, panels, v -> v instanceof org.telegram.ui.Gifts.ProfileGiftsContainer);
                for (android.view.View panel : panels) {
                    final java.util.List<android.view.View> bars = new ArrayList<>();
                    PromoDemoTargets.collect(panel, bars, v -> v instanceof org.telegram.ui.Components.ViewPagerFixed.TabsView);
                    for (android.view.View buttonRow : bars) {
                        org.telegram.ui.Components.ViewPagerFixed.TabsView tabs =
                            (org.telegram.ui.Components.ViewPagerFixed.TabsView) buttonRow;
                        org.telegram.ui.Components.RecyclerListView row = tabs.getTabsContainer();
                        for (int j = 0; j < row.getChildCount(); j++) {
                            android.view.View cell = row.getChildAt(j);
                            int pos = row.getChildAdapterPosition(cell);
                            if (pos >= 0 && tabs.getPageIdByPosition(pos) == id && PromoDemoTargets.visible(cell)) {
                                return PromoDemoTargets.center(cell);
                            }
                        }
                    }
                }
            }
            throw new PromoDemoTargets.NotFound(target + ": no visible collection tab");
        }
        if (!"item".equals(element) || label == null) {''')
    src.write_text(text)


if __name__=='__main__':patch(sys.argv[1])

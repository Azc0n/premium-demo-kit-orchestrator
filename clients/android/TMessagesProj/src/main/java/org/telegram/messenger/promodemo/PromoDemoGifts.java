package org.telegram.messenger.promodemo;

import android.os.Bundle;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.MessagesStorage;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_stars;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.LaunchActivity;
import org.telegram.ui.ProfileActivity;
import org.telegram.ui.Stars.StarsController;

import java.io.File;
import java.io.FileInputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;

/**
 * The gifts clip (pipeline/clips/gifts). Profile {@code "gifts": {"manifest": "assets/gifts.android.json", "selfGifts": n}}
 * with the iOS take's manifest (gifts = the account's collectibles {title, number, slug, issued, total, model {name, file},
 * pattern {name, file}, backdrop {name}}, plainGifts {title, file, stars}, backdrops [{id, name, center, edge, pattern,
 * text}], statusGift, pinnedGiftCount, upgradablePlain, giftsTabFirst, upgradeResult, resale {title, count, items}); a
 * contact's {@code "profileGifts": n}. Answers offline: payments.getSavedStarGifts (self / a contact; the appearance
 * screen's peer_color_available filter), getStarGiftCollections (none), getStarGifts (the catalogue: the plain gifts +
 * the resale gift), getStarGiftUpgradePreview, upgradeStarGift (the upgradeResult as the service message's unique gift),
 * getResaleStarGifts. Commands {@code openAppearance}, {@code openPeerGifts {peer}}, {@code openResale},
 * {@code resetStartScroll}, {@code popToStart}. Target {@code gift.item:<title>} (a gift tile on screen).
 */
public final class PromoDemoGifts {

    private static final String TAG = PromoDemo.TAG;
    private static JSONObject manifest;
    private static final HashMap<String, TLRPC.Document> docs = new HashMap<>();
    private static final HashMap<String, JSONObject> backdrops = new HashMap<>();
    private static ArrayList<TL_stars.SavedStarGift> selfGifts;
    private static final HashMap<Long, ArrayList<TL_stars.SavedStarGift>> peerGifts = new HashMap<>();
    private static int nextMsgId = 7000;

    private PromoDemoGifts() {
    }

    private static int account() {
        return UserConfig.selectedAccount;
    }

    private static JSONObject config() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null ? p.raw.optJSONObject("gifts") : null;
    }

    public static boolean active() {
        return config() != null;
    }

    private static synchronized JSONObject manifest() {
        if (manifest != null) {
            return manifest;
        }
        final JSONObject cfg = config();
        final PromoDemoProfile p = PromoDemo.getProfile();
        if (cfg == null || p == null) {
            return null;
        }
        final File f = p.resolve(cfg.optString("manifest", "assets/gifts.android.json"));
        try {
            final byte[] b = new byte[(int) f.length()];
            try (FileInputStream in = new FileInputStream(f)) {
                int off = 0, r;
                while (off < b.length && (r = in.read(b, off, b.length - off)) > 0) {
                    off += r;
                }
            }
            manifest = new JSONObject(new String(b, StandardCharsets.UTF_8));
            final JSONArray bd = manifest.optJSONArray("backdrops");
            for (int i = 0; bd != null && i < bd.length(); i++) {
                final JSONObject o = bd.optJSONObject(i);
                if (o != null) {
                    backdrops.put(o.optString("name"), o);
                }
            }
        } catch (Exception e) {
            Log.e(TAG, "gifts: manifest " + f, e);
        }
        return manifest;
    }

    private static synchronized TLRPC.Document doc(String path, String emoji) {
        TLRPC.Document d = docs.get(path);
        if (d != null) {
            return d;
        }
        final PromoDemoProfile p = PromoDemo.getProfile();
        try {
            final JSONObject media = new JSONObject();
            media.put("type", "sticker");
            media.put("path", path);
            media.put("emoji", emoji);
            final TLRPC.MessageMedia m = PromoDemoMedia.build(p, media, (int) (System.currentTimeMillis() / 1000));
            d = m != null ? m.document : null;
        } catch (Exception e) {
            Log.e(TAG, "gifts: doc " + path, e);
        }
        if (d != null) {
            // gifts draw their model / pattern through AnimatedEmojiDrawable: a path thumb unbalances
            // SwapAnimatedEmojiDrawable's canvas (as the seeder's custom emoji note says) — an empty size instead
            d.thumbs.clear();
            final TLRPC.TL_photoSizeEmpty thumb = new TLRPC.TL_photoSizeEmpty();
            thumb.type = "s";
            d.thumbs.add(thumb);
            docs.put(path, d);
        }
        return d;
    }

    private static int color(String hex, int fallback) {
        try {
            return Integer.parseInt(hex.replace("#", ""), 16);
        } catch (Exception e) {
            return fallback;
        }
    }

    private static TL_stars.TL_starGiftAttributeRarity rarity(int permille) {
        final TL_stars.TL_starGiftAttributeRarity r = new TL_stars.TL_starGiftAttributeRarity();
        r.permille = permille;
        return r;
    }

    private static TL_stars.starGiftAttributeModel model(JSONObject m) {
        final TL_stars.starGiftAttributeModel a = new TL_stars.starGiftAttributeModel();
        a.name = m.optString("name", "Model");
        a.document = doc(m.optString("file"), "🎁");
        a.rarity = rarity(m.optInt("permille", 15));
        return a;
    }

    private static TL_stars.starGiftAttributePattern pattern(JSONObject m) {
        final TL_stars.starGiftAttributePattern a = new TL_stars.starGiftAttributePattern();
        a.name = m.optString("name", "Pattern");
        a.document = doc(m.optString("file"), "✨");
        a.rarity = rarity(m.optInt("permille", 20));
        return a;
    }

    private static TL_stars.starGiftAttributeBackdrop backdrop(JSONObject m) {
        final JSONObject b = m.has("center") ? m : backdrops.get(m.optString("name"));
        final TL_stars.starGiftAttributeBackdrop a = new TL_stars.starGiftAttributeBackdrop();
        a.name = m.optString("name", "Backdrop");
        a.backdrop_id = b != null ? b.optInt("id", 0) : 0;
        a.center_color = color(b != null ? b.optString("center") : "", 0x80a4b8);
        a.edge_color = color(b != null ? b.optString("edge") : "", 0x607c91);
        a.pattern_color = color(b != null ? b.optString("pattern") : "", 0x15374b);
        a.text_color = color(b != null ? b.optString("text") : "", 0xc9e4f4);
        a.rarity = rarity(m.optInt("permille", 12));
        return a;
    }

    private static long baseId(String title) {
        return 0x6100_0000_0000L + (title.hashCode() & 0xffffffL);
    }

    static TL_stars.TL_starGiftUnique unique(JSONObject g, long ownerId, int numOverride) {
        final TL_stars.TL_starGiftUnique u = new TL_stars.TL_starGiftUnique();
        final String title = g.optString("title", "Gift");
        u.num = numOverride > 0 ? numOverride : g.optInt("number", 1);
        u.id = 0x6200_0000_0000L + (title.hashCode() & 0xffffL) * 100000L + u.num;
        u.gift_id = baseId(title);
        u.title = title;
        u.slug = title.replaceAll("[^A-Za-z]", "") + "-" + u.num;
        if (ownerId != 0) {
            final TLRPC.TL_peerUser owner = new TLRPC.TL_peerUser();
            owner.user_id = ownerId;
            u.owner_id = owner;
            u.flags |= 1;
        }
        u.attributes.add(model(g.optJSONObject("model") != null ? g.optJSONObject("model") : new JSONObject()));
        u.attributes.add(pattern(g.optJSONObject("pattern") != null ? g.optJSONObject("pattern") : new JSONObject()));
        u.attributes.add(backdrop(g.optJSONObject("backdrop") != null ? g.optJSONObject("backdrop") : new JSONObject()));
        u.availability_issued = g.optInt("issued", 1000);
        u.availability_total = g.optInt("total", 5000);
        return u;
    }

    private static TL_stars.TL_starGift plain(JSONObject g) {
        final TL_stars.TL_starGift s = new TL_stars.TL_starGift();
        final String title = g.optString("title", "Gift");
        s.id = baseId(title);
        s.title = title;
        s.sticker = doc(g.optString("file"), "🎁");
        s.stars = g.optLong("stars", 500);
        s.convert_stars = s.stars * 85 / 100;
        s.can_upgrade = true;
        s.upgrade_stars = 1000;
        s.limited = true;
        s.availability_total = 15000;
        s.availability_remains = 500;
        return s;
    }

    private static TL_stars.TL_savedStarGift saved(TL_stars.StarGift gift, long fromId, boolean pinned) {
        final TL_stars.TL_savedStarGift s = new TL_stars.TL_savedStarGift();
        s.gift = gift;
        s.date = (int) (System.currentTimeMillis() / 1000) - 86400 * (3 + nextMsgId % 40);
        if (fromId != 0) {
            final TLRPC.TL_peerUser from = new TLRPC.TL_peerUser();
            from.user_id = fromId;
            s.from_id = from;
            s.flags |= 2;
        }
        s.msg_id = nextMsgId++;
        s.flags |= 8;
        s.pinned_to_top = pinned;
        return s;
    }

    private static long contact(String name) {
        try {
            return PromoDemoScript.dialogId(name);
        } catch (Exception e) {
            return 0;
        }
    }

    /** The account's gifts: the pinned collectibles first, the upgradable plain gift, the rest. */
    private static synchronized ArrayList<TL_stars.SavedStarGift> selfGifts() {
        if (selfGifts != null) {
            return selfGifts;
        }
        selfGifts = new ArrayList<>();
        final JSONObject m = manifest();
        if (m == null) {
            return selfGifts;
        }
        final long self = UserConfig.getInstance(account()).getClientUserId();
        final long from = contact("Roberto");
        final JSONArray gifts = m.optJSONArray("gifts");
        final int pinned = m.optInt("pinnedGiftCount", 6);
        final ArrayList<TL_stars.SavedStarGift> rest = new ArrayList<>();
        for (int i = 0; gifts != null && i < gifts.length(); i++) {
            final TL_stars.TL_savedStarGift s = saved(unique(gifts.optJSONObject(i), self, 0), from, i < pinned);
            (i < pinned ? selfGifts : rest).add(s);
        }
        final JSONArray plains = m.optJSONArray("plainGifts");
        final String upgradable = m.optString("upgradablePlain", "");
        for (int i = 0; plains != null && i < plains.length(); i++) {
            final JSONObject g = plains.optJSONObject(i);
            final TL_stars.TL_savedStarGift s = saved(plain(g), from, false);
            if (upgradable.equals(g.optString("title"))) {
                s.can_upgrade = true;
                s.upgrade_stars = 1000; // prepaid by the sender: "Upgrade for Free", the upgrade page reads "Confirm"
                s.flags |= 1 << 6;
                rest.add(Math.min(rest.size(), 3), s); // in the grid's second row
            } else {
                rest.add(s);
            }
        }
        selfGifts.addAll(rest);
        return selfGifts;
    }

    /** A contact's {@code profileGifts} collectibles (the manifest's gifts with other numbers). */
    private static synchronized ArrayList<TL_stars.SavedStarGift> peerGifts(long userId, int count) {
        ArrayList<TL_stars.SavedStarGift> list = peerGifts.get(userId);
        if (list != null) {
            return list;
        }
        list = new ArrayList<>();
        final JSONObject m = manifest();
        // A collector may have a themed set unrelated to the viewer's own profile.
        final boolean themed = m != null && m.optJSONArray("peerGifts") != null;
        final JSONArray gifts = m != null ? m.optJSONArray(themed ? "peerGifts" : "gifts") : null;
        for (int i = 0; gifts != null && gifts.length() > 0 && i < count; i++) {
            final JSONObject g = gifts.optJSONObject((i + (themed ? 0 : 3)) % gifts.length());
            list.add(saved(unique(g, userId, g.optInt("number", 1) * 7 + 113 * (i + 1)), 0, i < 3));
        }
        peerGifts.put(userId, list);
        return list;
    }

    // Resolve first frames before a page is pushed. GiftCell uses this same 80dp RLottie cache key.
    // Keeping the receivers attached prevents eviction while the preceding native sheet is open.
    private static final ArrayList<org.telegram.messenger.ImageReceiver> prepared = new ArrayList<>();
    private static void prepareCollection(JSONArray entries) {
        for (int i = 0; entries != null && i < entries.length(); i++) {
            final JSONObject entry = entries.optJSONObject(i);
            final JSONObject model = entry != null ? entry.optJSONObject("model") : null;
            if (model == null) continue;
            final TLRPC.Document document = doc(model.optString("file"), "🎁");
            if (document == null) continue;
            final org.telegram.messenger.ImageReceiver receiver = new org.telegram.messenger.ImageReceiver();
            receiver.setAllowStartLottieAnimation(false);
            receiver.setAllowDecodeSingleFrame(true);
            receiver.onAttachedToWindow();
            receiver.setImage(org.telegram.messenger.ImageLocation.getForDocument(document),
                    "80_80_nolimit_pcache", null, null, (android.graphics.drawable.Drawable) null, document, 1);
            prepared.add(receiver);
        }
    }

    // ---- seeding

    /** Full users with their gift counts (self: the Gifts tab first), the emoji status, the Stars balance. */
    static void seed(PromoDemoSeeder seeder, java.util.Map<PromoDemoProfile.Peer, TLRPC.User> users, TLRPC.User self, java.util.Map<Long, TLRPC.TL_userFull> fullUsers) {
        final JSONObject m = manifest();
        if (m == null || self == null) {
            return;
        }
        final MessagesController mc = MessagesController.getInstance(account());
        TLRPC.TL_userFull full = fullUsers.get(self.id);
        if (full == null) {
            full = new TLRPC.TL_userFull();
            full.id = self.id;
            full.user = self;
            full.settings = new TLRPC.TL_peerSettings();
            full.notify_settings = new TLRPC.TL_peerNotifySettings();
        }
        full.stargifts_count = selfGifts().size();
        full.flags2 |= 256;
        if (m.optBoolean("giftsTabFirst", false)) {
            full.main_tab = new TLRPC.TL_profileTabGifts();
            full.flags2 |= 1 << 20;
        }
        fullUsers.put(self.id, full);
        mc.processUserInfo(self, full, false, false, 0, null, null, 0, false);
        // the status: the Winter Hat collectible
        final String status = m.optString("statusGift", "");
        final JSONArray gifts = m.optJSONArray("gifts");
        for (int i = 0; gifts != null && i < gifts.length(); i++) {
            final JSONObject g = gifts.optJSONObject(i);
            if (status.equals(g.optString("slug"))) {
                final TL_stars.TL_starGiftUnique u = unique(g, self.id, 0);
                final TLRPC.TL_emojiStatusCollectible es = new TLRPC.TL_emojiStatusCollectible();
                es.collectible_id = u.id;
                es.title = u.title + " #" + u.num;
                es.slug = u.slug;
                for (TL_stars.StarGiftAttribute a : u.attributes) {
                    if (a instanceof TL_stars.starGiftAttributeModel && ((TL_stars.starGiftAttributeModel) a).document != null) {
                        es.document_id = ((TL_stars.starGiftAttributeModel) a).document.id;
                    } else if (a instanceof TL_stars.starGiftAttributePattern && ((TL_stars.starGiftAttributePattern) a).document != null) {
                        es.pattern_document_id = ((TL_stars.starGiftAttributePattern) a).document.id;
                    } else if (a instanceof TL_stars.starGiftAttributeBackdrop) {
                        final TL_stars.starGiftAttributeBackdrop b = (TL_stars.starGiftAttributeBackdrop) a;
                        es.center_color = b.center_color;
                        es.edge_color = b.edge_color;
                        es.pattern_color = b.pattern_color;
                        es.text_color = b.text_color;
                    }
                }
                self.emoji_status = es;
                self.flags |= 1 << 30;
                mc.putUser(self, false, true);
            }
        }
        for (java.util.Map.Entry<PromoDemoProfile.Peer, TLRPC.User> e : users.entrySet()) {
            final int n = e.getKey().raw != null ? e.getKey().raw.optInt("profileGifts", 0) : 0;
            if (n <= 0) {
                continue;
            }
            final TLRPC.User u = e.getValue();
            TLRPC.TL_userFull f = fullUsers.get(u.id);
            if (f == null) {
                f = new TLRPC.TL_userFull();
                f.id = u.id;
                f.user = u;
                f.settings = new TLRPC.TL_peerSettings();
                f.notify_settings = new TLRPC.TL_peerNotifySettings();
            }
            f.stargifts_count = n;
            f.flags2 |= 256;
            fullUsers.put(u.id, f);
            mc.processUserInfo(u, f, false, false, 0, null, null, 0, false);
        }
        final long balance = PromoDemo.getProfile().raw.optLong("starsBalance", 0);
        if (balance > 0) {
            AndroidUtilities.runOnUIThread(() -> {
                final StarsController sc = StarsController.getInstance(account());
                sc.updateBalance(TL_stars.StarsAmount.ofStars(balance));
            });
        }
        AndroidUtilities.runOnUIThread(() -> {
            if (!prepared.isEmpty()) return;
            prepareCollection(m.optJSONArray("peerGifts"));
            final JSONObject market = m.optJSONObject("resale");
            if (market != null) prepareCollection(market.optJSONArray("items"));
            Log.i(TAG, "gifts: prepared " + prepared.size() + " collectibles");
        });
        Log.i(TAG, "gifts: self " + selfGifts().size() + " gifts");
    }

    // ---- answers

    private static long peerOf(TLRPC.InputPeer p) {
        if (p == null || p instanceof TLRPC.TL_inputPeerSelf) {
            return UserConfig.getInstance(account()).getClientUserId();
        }
        return p.user_id;
    }

    static TLObject respond(TLObject req) {
        if (!active()) {
            return null;
        }
        if (req instanceof TL_stars.getSavedStarGifts) {
            final TL_stars.getSavedStarGifts r = (TL_stars.getSavedStarGifts) req;
            final long peer = peerOf(r.peer);
            final ArrayList<TL_stars.SavedStarGift> all;
            if (peer == UserConfig.getInstance(account()).getClientUserId()) {
                all = selfGifts();
            } else {
                int n = 0;
                for (PromoDemoProfile.Peer p : PromoDemo.getProfile().peers) {
                    if (p.raw != null && p.raw.optInt("profileGifts", 0) > 0 && contact(p.displayName()) == peer) {
                        n = p.raw.optInt("profileGifts", 0);
                    }
                }
                all = peerGifts(peer, n);
            }
            final TL_stars.TL_payments_savedStarGifts res = new TL_stars.TL_payments_savedStarGifts();
            for (TL_stars.SavedStarGift s : all) {
                if ((r.peer_color_available || r.exclude_unupgradable && r.exclude_upgradable) && !(s.gift instanceof TL_stars.TL_starGiftUnique)) {
                    continue;
                }
                res.gifts.add(s);
            }
            res.count = res.gifts.size();
            res.next_offset = null;
            res.users.add(UserConfig.getInstance(account()).getCurrentUser());
            return res;
        }
        if (req instanceof TL_stars.TL_payments_getStarsStatus) {
            // the Stars balance (the resale store's pill waits for the TON balance too: 0)
            final TL_stars.TL_payments_starsStatus res = new TL_stars.TL_payments_starsStatus();
            if (((TL_stars.TL_payments_getStarsStatus) req).ton) {
                res.balance = new TL_stars.TL_starsTonAmount();
            } else {
                res.balance = TL_stars.StarsAmount.ofStars(PromoDemo.getProfile().raw.optLong("starsBalance", 0));
            }
            return res;
        }
        if (req instanceof TL_stars.getStarGiftCollections) {
            return new TL_stars.TL_starGiftCollections();
        }
        if (req instanceof TL_stars.getStarGifts) {
            final TL_stars.TL_starGifts res = new TL_stars.TL_starGifts();
            res.hash = 0x6175;
            final JSONObject m = manifest();
            final JSONArray plains = m != null ? m.optJSONArray("plainGifts") : null;
            for (int i = 0; plains != null && i < plains.length(); i++) {
                res.gifts.add(plain(plains.optJSONObject(i)));
            }
            final JSONObject resale = m != null ? m.optJSONObject("resale") : null;
            if (resale != null) {
                final TL_stars.TL_starGift g = new TL_stars.TL_starGift();
                g.title = resale.optString("title", "Neko Helmet");
                g.id = baseId(g.title);
                g.limited = true;
                g.sold_out = true;
                g.stars = 2500;
                g.availability_total = 15000;
                g.availability_remains = 0;
                g.availability_resale = resale.optInt("count", 1297);
                g.resell_min_stars = 2400;
                final JSONArray items = resale.optJSONArray("items");
                final JSONObject first = items != null && items.length() > 0 ? marketItem(items.optJSONObject(0)) : null;
                g.sticker = first != null && first.optJSONObject("model") != null ? doc(first.optJSONObject("model").optString("file"), "🎁") : null;
                res.gifts.add(g);
            }
            return res;
        }
        if (req instanceof TL_stars.getStarGiftUpgradePreview) {
            final TL_stars.starGiftUpgradePreview res = new TL_stars.starGiftUpgradePreview();
            final JSONObject m = manifest();
            final JSONArray gifts = m != null ? m.optJSONArray(m.has("upgradeSamples") ? "upgradeSamples" : "gifts") : null;
            for (int i = 0; gifts != null && i < gifts.length(); i++) {
                final JSONObject g = gifts.optJSONObject(i);
                if (g.optJSONObject("model") != null) res.sample_attributes.add(model(g.optJSONObject("model")));
                if (g.optJSONObject("pattern") != null) res.sample_attributes.add(pattern(g.optJSONObject("pattern")));
                if (g.optJSONObject("backdrop") != null) res.sample_attributes.add(backdrop(g.optJSONObject("backdrop")));
            }
            return res;
        }
        if (req instanceof TL_stars.upgradeStarGift) {
            return upgrade();
        }
        if (req instanceof TL_stars.getResaleStarGifts) {
            final TL_stars.resaleStarGifts res = new TL_stars.resaleStarGifts();
            final JSONObject m = manifest();
            final JSONObject resale = m != null ? m.optJSONObject("resale") : null;
            final JSONArray items = resale != null ? resale.optJSONArray("items") : null;
            final long seller = contact("Roberto");
            for (int i = 0; items != null && i < items.length(); i++) {
                final JSONObject it = items.optJSONObject(i);
                final JSONObject g = marketItem(it);
                if (g == null) continue;
                JSONObject copy;
                try {
                    copy = new JSONObject(g.toString());
                    copy.put("title", resale.optString("title", "Neko Helmet"));
                } catch (Exception e) {
                    copy = g;
                }
                final TL_stars.TL_starGiftUnique u = unique(copy, seller, it.optInt("number", 1));
                u.resell_amount = new ArrayList<>();
                u.resell_amount.add(TL_stars.StarsAmount.ofStars(it.optLong("stars", 3000)));
                u.flags |= 16;
                res.gifts.add(u);
            }
            res.count = resale != null ? resale.optInt("count", res.gifts.size()) : res.gifts.size();
            res.next_offset = null;
            return res;
        }
        return null;
    }

    /** Support independent marketplace listings. A catalog of a single model family should never be
     * synthesized by cycling the account's unrelated gifts and changing just the title. */
    private static JSONObject marketItem(JSONObject item) {
        if (item == null) return null;
        if (item.has("model") && item.has("backdrop") && item.has("pattern")) return item;
        return giftBySlug(item.optString("gift"));
    }

    private static JSONObject giftBySlug(String slug) {
        final JSONObject m = manifest();
        final JSONArray gifts = m != null ? m.optJSONArray("gifts") : null;
        for (int i = 0; gifts != null && i < gifts.length(); i++) {
            if (slug.equals(gifts.optJSONObject(i).optString("slug"))) {
                return gifts.optJSONObject(i);
            }
        }
        return null;
    }

    /** upgradeStarGift: the plain gift becomes the manifest's upgradeResult (a service message with the unique gift). */
    private static TLObject upgrade() {
        final JSONObject m = manifest();
        final JSONObject result = m != null ? m.optJSONObject("upgradeResult") : null;
        if (result == null) {
            return null;
        }
        final long self = UserConfig.getInstance(account()).getClientUserId();
        final TL_stars.TL_starGiftUnique u = unique(result, self, 0);
        final TLRPC.TL_messageActionStarGiftUnique action = new TLRPC.TL_messageActionStarGiftUnique();
        action.upgrade = true;
        action.saved = true;
        action.gift = u;
        final TLRPC.TL_messageService msg = new TLRPC.TL_messageService();
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        msg.id = seeder != null ? seeder.allocateMessageId() : 900000;
        final long from = contact("Roberto");
        final TLRPC.TL_peerUser peer = new TLRPC.TL_peerUser();
        peer.user_id = from != 0 ? from : self;
        msg.peer_id = peer;
        final TLRPC.TL_peerUser fromPeer = new TLRPC.TL_peerUser();
        fromPeer.user_id = self;
        msg.from_id = fromPeer;
        msg.flags |= 256;
        msg.out = true;
        msg.date = (int) (System.currentTimeMillis() / 1000);
        msg.action = action;
        final org.telegram.tgnet.tl.TL_update.TL_updateNewMessage upd = new org.telegram.tgnet.tl.TL_update.TL_updateNewMessage();
        upd.message = msg;
        upd.pts = MessagesStorage.getInstance(account()).getLastPtsValue() + 1;
        upd.pts_count = 1;
        final TLRPC.TL_updates updates = new TLRPC.TL_updates();
        updates.updates.add(upd);
        updates.date = msg.date;
        updates.users.add(UserConfig.getInstance(account()).getCurrentUser());
        // the saved list follows (the profile's grid shows the upgraded gift)
        for (TL_stars.SavedStarGift s : selfGifts()) {
            if (s.can_upgrade && s.gift instanceof TL_stars.TL_starGift) {
                s.gift = u;
                s.can_upgrade = false;
            }
        }
        Log.i(TAG, "gifts: upgraded to " + u.title + " #" + u.num);
        return updates;
    }

    // ---- commands

    private static ProfileActivity startProfile() {
        final BaseFragment last = LaunchActivity.getLastFragment();
        if (last == null || last.getParentLayout() == null) {
            return null;
        }
        for (BaseFragment f : last.getParentLayout().getFragmentStack()) {
            if (f instanceof ProfileActivity) {
                return (ProfileActivity) f;
            }
        }
        return null;
    }

    static void command(String name, JSONObject params) {
        PromoDemoScript.ui(() -> {
            final BaseFragment last = LaunchActivity.getLastFragment();
            switch (name) {
                case "openAppearance":
                    PromoDemoWindows.dismissAll(); // the gift sheet slides away as the appearance screen comes in
                    if (last != null) {
                        last.presentFragment(new org.telegram.ui.PeerColorActivity(0).startOnProfile());
                    }
                    break;
                case "openPeerGifts": {
                    final long uid = PromoDemoScript.dialogId(params != null ? params.optString("peer", "") : "");
                    final Bundle args = new Bundle();
                    args.putLong("user_id", uid);
                    args.putBoolean("open_gifts", true);
                    if (last != null) {
                        last.presentFragment(new ProfileActivity(args));
                    }
                    break;
                }
                case "openResale": {
                    final JSONObject m = manifest();
                    final JSONObject resale = m != null ? m.optJSONObject("resale") : null;
                    final String title = resale != null ? resale.optString("title", "Neko Helmet") : "Neko Helmet";
                    if (last != null) {
                        last.presentFragment(new org.telegram.ui.Gifts.ResaleGiftsFragment(0, title, baseId(title), null));
                    }
                    break;
                }
                case "resetStartScroll": {
                    // the start's scroll undone exactly (params.by dp; scrollToPosition(0) would pull the avatar open)
                    final ProfileActivity p = startProfile();
                    if (p != null && p.getListView() != null) {
                        p.getListView().scrollBy(0, -AndroidUtilities.dp((float) (params != null ? params.optDouble("by", 0) : 0)));
                    }
                    break;
                }
                case "popToStart": {
                    final ProfileActivity p = startProfile();
                    if (last == null || p == null || last == p) {
                        break;
                    }
                    final ArrayList<BaseFragment> stack = new ArrayList<>(last.getParentLayout().getFragmentStack());
                    boolean above = false;
                    for (BaseFragment f : stack) {
                        if (f == p) {
                            above = true;
                            continue;
                        }
                        if (above && f != last) {
                            last.getParentLayout().removeFragmentFromStack(f);
                        }
                    }
                    last.finishFragment(params == null || params.optBoolean("animated", true));
                    // params.unscroll dp: the start's scroll undone once the profile is attached again (the pop has
                    // just put its view back; a hidden fragment's list ignores scrollBy)
                    final float unscroll = params != null ? (float) params.optDouble("unscroll", 0) : 0;
                    if (unscroll != 0 && p.getListView() != null) {
                        p.getListView().post(() -> p.getListView().scrollBy(0, -AndroidUtilities.dp(unscroll)));
                    }
                    break;
                }
            }
            return null;
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", name));
    }

    /** gift.item:<title prefix> — a gift tile on screen (profile grid, appearance list, resale list). */
    static PromoDemoAutopilot.Point target(String element, String label, String target) {
        if (!"item".equals(element) || label == null) {
            throw new PromoDemoTargets.NotFound("unknown gift target '" + target + "' (gift.item:<title>)");
        }
        final ArrayList<String> seen = new ArrayList<>();
        for (android.view.View root : PromoDemoWindows.roots()) {
            final java.util.List<android.view.View> cells = new ArrayList<>();
            PromoDemoTargets.collect(root, cells, v -> v instanceof org.telegram.ui.Gifts.GiftSheet.GiftCell || v instanceof org.telegram.ui.PeerColorActivity.GiftCell);
            for (android.view.View v : cells) {
                String title = null;
                if (v instanceof org.telegram.ui.Gifts.GiftSheet.GiftCell) {
                    final org.telegram.ui.Gifts.GiftSheet.GiftCell c = (org.telegram.ui.Gifts.GiftSheet.GiftCell) v;
                    TL_stars.StarGift g = c.getGift();
                    if (g == null && c.getSavedGift() != null) {
                        g = c.getSavedGift().gift;
                    }
                    title = g != null ? g.title : null;
                } else {
                    // the appearance screen's cell keeps the gift's id only
                    final long id = ((org.telegram.ui.PeerColorActivity.GiftCell) v).id;
                    for (TL_stars.SavedStarGift s : selfGifts()) {
                        if (s.gift != null && s.gift.id == id) {
                            title = s.gift.title;
                        }
                    }
                }
                seen.add(title);
                if (title != null && title.toLowerCase().startsWith(label.toLowerCase()) && PromoDemoTargets.visible(v)) {
                    return PromoDemoTargets.center(v);
                }
            }
        }
        throw new PromoDemoTargets.NotFound(target + ": no gift tile '" + label + "' on screen; tiles: " + seen);
    }
}

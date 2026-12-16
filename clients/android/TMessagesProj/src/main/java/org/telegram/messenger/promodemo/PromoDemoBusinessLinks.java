package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_account;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

/**
 * The business_links clip (pipeline/clips/business_links): Telegram Business chat links offline.
 *
 * Profile keys: {@code "businessLinks": [{"title"?, "slug", "message", "clicks"}]} (the Links to Chat list) and
 * {@code "businessLinksDemo": {"newLinkSlug", "resolve": {"<slug>": {"peer", "message"}}, "website": {"url", "htmlPath"},
 * "phoneLink": true}}. Answers: account.getBusinessChatLinks (the seeded links), account.createBusinessChatLink (an
 * empty link with newLinkSlug, never drawn in the list: {@link #isHidden}), account.resolveBusinessChatLink (the peer and
 * its preset message), account.getPrivacy for the phone keys (allow all: the list footer shows t.me/+phone too).
 * editBusinessChatLink stays unanswered (no "saved" bulletin, no discard alert). The in-app browser loads
 * website.htmlPath for website.url ({@link #websiteHtml}).
 */
public final class PromoDemoBusinessLinks {
    private static final String TAG = PromoDemo.TAG;

    private PromoDemoBusinessLinks() {
    }

    private static JSONObject demo() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONObject("businessLinksDemo") : null;
    }

    private static String url(String slug) {
        return "https://t.me/m/" + slug;
    }

    /** The demo's freshly created link: filtered out of the list for the whole take (BusinessLinksActivity.fillItems). */
    public static boolean isHidden(TL_account.TL_businessChatLink link) {
        if (!PromoDemo.isEnabled() || link == null || link.link == null) {
            return false;
        }
        final JSONObject d = demo();
        final String slug = d != null ? d.optString("newLinkSlug", null) : null;
        return slug != null && link.link.endsWith("/" + slug);
    }

    static TLObject respond(TLObject req) {
        final PromoDemoProfile profile = PromoDemo.getProfile();
        if (profile == null || profile.raw == null) {
            return null;
        }
        final JSONObject d = demo();
        if (req instanceof TL_account.getBusinessChatLinks) {
            final JSONArray arr = profile.raw.optJSONArray("businessLinks");
            if (arr == null) {
                return null;
            }
            final TL_account.businessChatLinks res = new TL_account.businessChatLinks();
            for (int i = 0; i < arr.length(); i++) {
                final JSONObject o = arr.optJSONObject(i);
                if (o == null) {
                    continue;
                }
                final TL_account.TL_businessChatLink l = new TL_account.TL_businessChatLink();
                l.link = url(o.optString("slug"));
                l.message = o.optString("message", "");
                l.views = o.optInt("clicks", 0);
                if (o.has("title")) {
                    l.title = o.optString("title");
                    l.flags |= 2;
                }
                res.links.add(l);
            }
            Log.i(TAG, "business links: " + res.links.size());
            return res;
        }
        if (d == null) {
            return null;
        }
        if (req instanceof TL_account.createBusinessChatLink && d.has("newLinkSlug")) {
            final TL_account.TL_businessChatLink l = new TL_account.TL_businessChatLink();
            l.link = url(d.optString("newLinkSlug"));
            l.message = "";
            return l;
        }
        if (req instanceof TL_account.resolveBusinessChatLink) {
            final String slug = ((TL_account.resolveBusinessChatLink) req).slug;
            final JSONObject map = d.optJSONObject("resolve");
            final JSONObject r = map != null && slug != null ? map.optJSONObject(slug) : null;
            final PromoDemoSeeder seeder = PromoDemo.getSeeder();
            final TLRPC.User user = r != null && seeder != null ? seeder.user(r.optString("peer")) : null;
            if (user == null) {
                Log.w(TAG, "resolveBusinessChatLink " + slug + ": no such link or peer in the profile");
                return null;
            }
            final TL_account.resolvedBusinessChatLinks res = new TL_account.resolvedBusinessChatLinks();
            final TLRPC.TL_peerUser peer = new TLRPC.TL_peerUser();
            peer.user_id = user.id;
            res.peer = peer;
            res.message = r.optString("message", "");
            res.users.add(user);
            return res;
        }
        if (req instanceof TL_account.getPrivacy && d.optBoolean("phoneLink", false)) {
            final TLRPC.InputPrivacyKey key = ((TL_account.getPrivacy) req).key;
            if (key instanceof TLRPC.TL_inputPrivacyKeyPhoneNumber || key instanceof TLRPC.TL_inputPrivacyKeyAddedByPhone) {
                final TL_account.privacyRules res = new TL_account.privacyRules();
                res.rules.add(new TLRPC.TL_privacyValueAllowAll());
                return res;
            }
        }
        return null;
    }

    /** The website the in-app browser shows for `url` (website.url, any trailing path / query), or null. */
    public static String websiteHtml(String url) {
        if (!PromoDemo.isEnabled() || url == null) {
            return null;
        }
        final JSONObject d = demo();
        final JSONObject site = d != null ? d.optJSONObject("website") : null;
        final PromoDemoProfile profile = PromoDemo.getProfile();
        if (site == null || profile == null) {
            return null;
        }
        final String base = site.optString("url", "");
        if (base.isEmpty() || !url.startsWith(base.endsWith("/") ? base.substring(0, base.length() - 1) : base)) {
            return null;
        }
        final File file = new File(profile.dir, site.optString("htmlPath", ""));
        try (FileInputStream in = new FileInputStream(file)) {
            final byte[] data = new byte[(int) file.length()];
            int off = 0;
            while (off < data.length) {
                final int n = in.read(data, off, data.length - off);
                if (n < 0) {
                    break;
                }
                off += n;
            }
            // the page's own timeline runs in clip time: it reads the capture's time scale from a global
            return new String(data, StandardCharsets.UTF_8).replace("__PROMO_TIME_SCALE__", String.valueOf(PromoDemo.timeScale()));
        } catch (IOException e) {
            Log.w(TAG, "website " + file, e);
            return null;
        }
    }
}

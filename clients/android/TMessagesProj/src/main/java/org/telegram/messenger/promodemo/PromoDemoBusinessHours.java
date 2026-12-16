package org.telegram.messenger.promodemo;

import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.text.TextUtils;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.tgnet.SerializedData;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.Vector;
import org.telegram.tgnet.tl.TL_account;
import org.telegram.tgnet.tl.TL_stories;

import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.TimeZone;

/**
 * A business profile (the Premium "business_hours" / "business_location" clips): the TL builders for a contact's
 * {@code businessHours} and {@code businessLocation}, the timezone list the hours cell needs (seeded as the
 * {@code mainconfig} "timezones" preference and answered to help.getTimezonesList, so the device's own zone is known and
 * no "my time / local time" pill appears), the server answers the profile screen asks for (stories.getPinnedStories =
 * the contact's {@code posts}, messages.getSearchCounters = the contact's {@code sharedMediaTabs}; users.getFullUser is
 * left unanswered because the seeder hands the full user to MessagesController itself), and the offline map snapshot
 * of the location row ({@code mapSnapshotPath}). Everything is behind PromoDemo.isEnabled() and the profile keys;
 * without them the app is untouched.
 *
 * Profile keys (a contact): {@code "bio"}, {@code "emojiStatus"} (a customEmoji name) + {@code "emojiStatusAlt"},
 * {@code "businessHours": {"timezone": "device" | "<IANA id>", "weekly": [{"day": "Mon".."Sun", "open": "09:00",
 * "close": "18:00"}, …]}} ("00:00"–"24:00" = open 24 hours, a day absent = closed; the week starts Monday as in
 * businessWeeklyOpen), {@code "businessLocation": {"address", "latitude", "longitude"}}, {@code "posts": [{"type":
 * "photo", "path", "time"}]} (pinned profile posts = the "Posts" tab; not the chat list's active stories),
 * {@code "sharedMediaTabs": ["media", "files", "links", "music", "voice", "gifs"]} (the tab strip without any media
 * message: each name is answered as a count of 1). Top level: {@code "mapSnapshotPath"} (the location row's thumbnail,
 * any image; drawn as the 44 dp rounded square instead of the web file upload.getWebFile, which is never answered) and
 * {@code "mapImagePath"} (the business_location clip: the Location screen's map, drawn by LocationActivity's demo
 * overlay with the app's pin at the camera's point instead of the map provider's tiles, which never arrive offline;
 * the map provider is then not initialised at all).
 */
public final class PromoDemoBusinessHours {

    private static final String TAG = PromoDemo.TAG;
    private static final String[] DAYS = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"};

    private static PromoDemoProfile profile;
    private static boolean active;
    private static final Set<String> zoneIds = new LinkedHashSet<>();
    private static Bitmap mapSnapshot;
    private static boolean mapTried;
    private static Bitmap mapImage;
    private static boolean mapImageTried;

    private PromoDemoBusinessHours() {}

    // ---------------------------------------------------------------- profile

    /** Called from {@link PromoDemo#installIfRequested} (before the early preferences are written). */
    static void prepare(PromoDemoProfile p) {
        profile = p;
        active = false;
        zoneIds.clear();
        mapSnapshot = null;
        mapTried = false;
        mapImage = null;
        mapImageTried = false;
        if (p == null) {
            return;
        }
        zoneIds.add(TimeZone.getDefault().getID());
        active = p.me != null && !p.me.posts.isEmpty();
        for (PromoDemoProfile.Peer peer : p.peers) {
            if (peer.businessHours != null || peer.businessLocation != null || !peer.posts.isEmpty() || !peer.sharedMediaTabs.isEmpty() || !TextUtils.isEmpty(peer.bio)) {
                active = true;
            }
            if (peer.businessHours != null) {
                zoneIds.add(timezoneId(peer.businessHours.optString("timezone", "device")));
            }
        }
        if (active) {
            Log.i(TAG, "business profile data in the profile; timezones " + zoneIds);
        }
    }

    /** A profile with business data (hours, location, posts, shared-media tabs or a bio) is loaded. */
    public static boolean isActive() {
        return PromoDemo.isEnabled() && active;
    }

    /** "device" = the emulator's own zone (no timezone switch pill in the hours cell), else the IANA id as given. */
    static String timezoneId(String spec) {
        if (TextUtils.isEmpty(spec) || "device".equalsIgnoreCase(spec) || "local".equalsIgnoreCase(spec)) {
            return TimeZone.getDefault().getID();
        }
        return spec;
    }

    // ---------------------------------------------------------------- TL builders

    /** {"timezone", "weekly": [{"day", "open", "close"}]} → businessWorkHours (week minutes from Monday 00:00, sorted). */
    static TL_account.TL_businessWorkHours workHours(JSONObject spec) {
        final TL_account.TL_businessWorkHours hours = new TL_account.TL_businessWorkHours();
        hours.timezone_id = timezoneId(spec.optString("timezone", "device"));
        final JSONArray weekly = spec.optJSONArray("weekly");
        for (int i = 0; weekly != null && i < weekly.length(); i++) {
            final JSONObject o = weekly.optJSONObject(i);
            if (o == null) {
                continue;
            }
            final int day = dayIndex(o.optString("day", ""));
            if (day < 0) {
                Log.w(TAG, "businessHours: unknown day '" + o.optString("day") + "'");
                continue;
            }
            final TL_account.TL_businessWeeklyOpen open = new TL_account.TL_businessWeeklyOpen();
            open.start_minute = day * 24 * 60 + minutes(o.optString("open", "09:00"));
            open.end_minute = day * 24 * 60 + minutes(o.optString("close", "18:00"));
            if (open.end_minute <= open.start_minute) {
                Log.w(TAG, "businessHours: '" + o + "' closes before it opens, skipped");
                continue;
            }
            hours.weekly_open.add(open);
        }
        Collections.sort(hours.weekly_open, (a, b) -> Integer.compare(a.start_minute, b.start_minute));
        final TimeZone zone = TimeZone.getTimeZone(hours.timezone_id);
        final java.util.Calendar c = java.util.Calendar.getInstance(zone);
        final int nowMinute = ((7 + c.get(java.util.Calendar.DAY_OF_WEEK) - 2) % 7) * 24 * 60 + c.get(java.util.Calendar.HOUR_OF_DAY) * 60 + c.get(java.util.Calendar.MINUTE);
        for (TL_account.TL_businessWeeklyOpen w : hours.weekly_open) {
            if (nowMinute >= w.start_minute && nowMinute <= w.end_minute) {
                hours.open_now = true;
                hours.flags |= 1;
            }
        }
        return hours;
    }

    /** {"address", "latitude", "longitude"} → businessLocation (the geo point only when both coordinates are given). */
    static TLRPC.TL_businessLocation location(JSONObject spec) {
        final TLRPC.TL_businessLocation loc = new TLRPC.TL_businessLocation();
        loc.address = spec.optString("address", "");
        if (spec.has("latitude") && spec.has("longitude")) {
            final TLRPC.TL_geoPoint geo = new TLRPC.TL_geoPoint();
            geo.lat = spec.optDouble("latitude", 0);
            geo._long = spec.optDouble("longitude", 0);
            geo.access_hash = 1;
            loc.geo_point = geo;
            loc.flags |= 1;
        }
        return loc;
    }

    private static int dayIndex(String day) {
        final String d = day.trim().toLowerCase(Locale.US);
        for (int i = 0; i < DAYS.length; i++) {
            if (d.startsWith(DAYS[i])) {
                return i;
            }
        }
        return -1;
    }

    /** "HH:MM" → minutes of the day ("24:00" = 1440). */
    private static int minutes(String hhmm) {
        final String[] parts = hhmm.trim().split(":");
        final int h = Integer.parseInt(parts[0].trim());
        final int m = parts.length > 1 ? Integer.parseInt(parts[1].trim()) : 0;
        return h * 60 + m;
    }

    // ---------------------------------------------------------------- timezones

    /** The server's timezone list: the device's zone and every zone a profile's hours name, offsets as of now. */
    static TLRPC.TL_help_timezonesList timezonesList() {
        final TLRPC.TL_help_timezonesList list = new TLRPC.TL_help_timezonesList();
        final long now = System.currentTimeMillis();
        for (String id : zoneIds) {
            final TLRPC.TL_timezone tz = new TLRPC.TL_timezone();
            tz.id = id;
            tz.name = id.replace("/", ", ").replace("_", " ");
            tz.utc_offset = TimeZone.getTimeZone(id).getOffset(now) / 1000;
            list.timezones.add(tz);
        }
        list.hash = zoneIds.hashCode();
        return list;
    }

    /**
     * Called from {@link PromoDemoSeeder#writeEarlyPreferences}: the list TimezonesController.load() reads from the
     * "timezones" main-settings preference, so the hours cell knows the business zone's offset on its very first bind
     * (help.getTimezonesList is answered too, with the same list).
     */
    static void writeTimezonesPreference(SharedPreferences.Editor main) {
        if (!active) {
            return;
        }
        try {
            final TLRPC.TL_help_timezonesList list = timezonesList();
            final SerializedData data = new SerializedData(list.getObjectSize());
            list.serializeToStream(data);
            main.putString("timezones", org.telegram.messenger.Utilities.bytesToHex(data.toByteArray()));
        } catch (Throwable e) {
            Log.e(TAG, "timezones preference", e);
        }
    }

    // ---------------------------------------------------------------- the server's answers

    /**
     * Called from {@link PromoDemo#handleRequest} after the other demos' responders. Null = not ours (swallowed):
     * users.getFullUser stays unanswered on purpose (the seeder already handed the identical full user to
     * MessagesController; an answer would replace it and re-lay the profile out during the take).
     */
    static TLObject respond(TLObject req) {
        if (!isActive()) {
            return null;
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (req instanceof TLRPC.TL_help_getTimezonesList) {
            Log.i(TAG, "business: answering help.getTimezonesList with " + zoneIds);
            return timezonesList();
        }
        if (req instanceof TLRPC.TL_users_getFullUser) {
            final TLRPC.InputUser id = ((TLRPC.TL_users_getFullUser) req).id;
            Log.i(TAG, "business: users.getFullUser(" + (id != null ? id.user_id : 0) + ") left unanswered (the full user is seeded)");
            return null;
        }
        if (req instanceof TL_stories.TL_stories_getPinnedStories && seeder != null) {
            final TL_stories.TL_stories_getPinnedStories r = (TL_stories.TL_stories_getPinnedStories) req;
            final long did = peerId(r.peer);
            final TL_stories.TL_stories_stories res = seeder.pinnedStories(did);
            if (res != null) {
                Log.i(TAG, "business: answering stories.getPinnedStories(" + did + ") with " + res.stories.size() + " posts (offset " + r.offset_id + ")");
                if (r.offset_id > 0) {
                    final TL_stories.TL_stories_stories page = new TL_stories.TL_stories_stories();
                    page.count = res.count;
                    page.users.addAll(res.users);
                    for (TL_stories.StoryItem s : res.stories) {
                        if (s.id < r.offset_id) {
                            page.stories.add(s);
                        }
                    }
                    return page;
                }
                return res;
            }
        }
        if (req instanceof TLRPC.TL_messages_getSearchCounters && seeder != null) {
            final TLRPC.TL_messages_getSearchCounters r = (TLRPC.TL_messages_getSearchCounters) req;
            final long did = peerId(r.peer);
            final List<String> tabs = seeder.sharedMediaTabs(did);
            if (tabs != null) {
                final Vector<TLRPC.TL_messages_searchCounter> res = new Vector<>(TLRPC.TL_messages_searchCounter::TLdeserialize);
                for (TLRPC.MessagesFilter filter : r.filters) {
                    final TLRPC.TL_messages_searchCounter counter = new TLRPC.TL_messages_searchCounter();
                    counter.filter = filter;
                    counter.count = tabs.contains(tabName(filter)) ? 1 : 0;
                    res.objects.add(counter);
                }
                Log.i(TAG, "business: answering messages.getSearchCounters(" + did + ") for tabs " + tabs);
                return res;
            }
        }
        return null;
    }

    private static String tabName(TLRPC.MessagesFilter filter) {
        if (filter instanceof TLRPC.TL_inputMessagesFilterPhotoVideo || filter instanceof TLRPC.TL_inputMessagesFilterPhotos) {
            return "media";
        } else if (filter instanceof TLRPC.TL_inputMessagesFilterDocument) {
            return "files";
        } else if (filter instanceof TLRPC.TL_inputMessagesFilterUrl) {
            return "links";
        } else if (filter instanceof TLRPC.TL_inputMessagesFilterMusic) {
            return "music";
        } else if (filter instanceof TLRPC.TL_inputMessagesFilterRoundVoice || filter instanceof TLRPC.TL_inputMessagesFilterVoice) {
            return "voice";
        } else if (filter instanceof TLRPC.TL_inputMessagesFilterGif) {
            return "gifs";
        }
        return "";
    }

    private static long peerId(TLRPC.InputPeer peer) {
        if (peer instanceof TLRPC.TL_inputPeerUser) {
            return ((TLRPC.TL_inputPeerUser) peer).user_id;
        } else if (peer instanceof TLRPC.TL_inputPeerChat) {
            return -((TLRPC.TL_inputPeerChat) peer).chat_id;
        } else if (peer instanceof TLRPC.TL_inputPeerChannel) {
            return -((TLRPC.TL_inputPeerChannel) peer).channel_id;
        } else if (peer instanceof TLRPC.TL_inputPeerSelf) {
            return org.telegram.messenger.UserConfig.getInstance(0).getClientUserId();
        }
        return 0;
    }

    // ---------------------------------------------------------------- the map snapshot

    /** The location row's thumbnail (profile "mapSnapshotPath", decoded once, ≤ 512 px); null = none (the app's web file). */
    public static Bitmap mapSnapshot() {
        if (!PromoDemo.isEnabled() || profile == null || profile.raw == null) {
            return null;
        }
        if (mapTried) {
            return mapSnapshot;
        }
        mapTried = true;
        final String path = profile.raw.optString("mapSnapshotPath", null);
        if (TextUtils.isEmpty(path)) {
            return null;
        }
        final File f = profile.resolve(path);
        if (f == null || !f.exists()) {
            Log.w(TAG, "mapSnapshotPath missing: " + f);
            return null;
        }
        try {
            final BitmapFactory.Options bounds = new BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            BitmapFactory.decodeFile(f.getAbsolutePath(), bounds);
            final BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inSampleSize = 1;
            while (Math.max(bounds.outWidth, bounds.outHeight) / opts.inSampleSize > 512) {
                opts.inSampleSize *= 2;
            }
            mapSnapshot = BitmapFactory.decodeFile(f.getAbsolutePath(), opts);
            Log.i(TAG, "map snapshot: " + f + " " + (mapSnapshot != null ? mapSnapshot.getWidth() + "x" + mapSnapshot.getHeight() : "failed"));
        } catch (Throwable e) {
            Log.e(TAG, "map snapshot", e);
        }
        return mapSnapshot;
    }

    /**
     * The Location screen's map (profile "mapImagePath", decoded once, ≤ 4096 px, drawn 1 image px per screen px with its
     * centre at the camera's point by LocationActivity's demo overlay); null = none (the real map provider).
     */
    public static Bitmap mapImage() {
        if (!PromoDemo.isEnabled() || profile == null || profile.raw == null) {
            return null;
        }
        if (mapImageTried) {
            return mapImage;
        }
        mapImageTried = true;
        final String path = profile.raw.optString("mapImagePath", null);
        if (TextUtils.isEmpty(path)) {
            return null;
        }
        final File f = profile.resolve(path);
        if (f == null || !f.exists()) {
            Log.w(TAG, "mapImagePath missing: " + f);
            return null;
        }
        try {
            final BitmapFactory.Options bounds = new BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            BitmapFactory.decodeFile(f.getAbsolutePath(), bounds);
            final BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inSampleSize = 1;
            while (Math.max(bounds.outWidth, bounds.outHeight) / opts.inSampleSize > 4096) {
                opts.inSampleSize *= 2;
            }
            mapImage = BitmapFactory.decodeFile(f.getAbsolutePath(), opts);
            Log.i(TAG, "map image: " + f + " " + (mapImage != null ? mapImage.getWidth() + "x" + mapImage.getHeight() : "failed"));
        } catch (Throwable e) {
            Log.e(TAG, "map image", e);
        }
        return mapImage;
    }
}

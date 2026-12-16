package org.telegram.messenger.promodemo;

import org.telegram.ui.ActionBar.Theme;

import android.text.TextUtils;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The demo profile: everything the demo screens show comes from this JSON file
 * (tools/promo-demo/stories/profile.json), never from code. Paths are relative to the file.
 */
public final class PromoDemoProfile {

    public static final class Message {
        public boolean incoming = true;
        public boolean read;
        public String text = "";
        public String from;       // sender name (groups)
        public String time;       // "9:41 PM" / "21:41"
        public String weekday;    // "Fri" → most recent such day
        public long age;          // seconds before now (alternative to time)
        public int daysAgo;       // saved_tags: the time on the day this many days before today
        public int views;
        public int date;          // resolved unix time
        public String markdownPath; // an article (rich message) from this markdown file instead of text
        public org.json.JSONObject media; // voice | sticker | file (PromoDemoMedia), staged locally
        public int replyTo = -1;  // more_upload: the index (in this chat's messages) of the message it replies to
        public JSONObject raw;    // the message's own JSON (clip keys: translations, reactions)
    }

    public static final class Story {
        public String type = "video";
        public String path;
        public double duration;
        public int width = 1080;
        public int height = 1920;
        public String caption = "";
        public String time;           // "8:52 PM" (today); default: one hour ago
        public int date;
        public byte[] strippedThumb;  // base64 in JSON ("strippedThumb") or the <path>.stripped sidecar made by prepare.py
    }

    public static final class Peer {
        public String kind;           // user | group | channel | saved
        public JSONObject raw;        // the contact's own JSON (clip keys read by their helpers: bot, businessBot, managedByBot…)
        public String firstName = "";
        public String lastName = "";
        public String title;          // groups/channels
        public String username;
        public String phone;
        public String avatarPath;
        public String emoji;
        public boolean premium, verified, contact = true, pinned, muted, isOnline;
        public boolean archived;          // advanced_chat_management: the chat lives in the Archived Chats folder
        public String lastSeen;       // recently | justNow | online
        public int unread;
        public int memberCount;
        public List<String> members = new ArrayList<>();
        public List<Story> stories = new ArrayList<>();
        public List<Message> messages = new ArrayList<>();
        // a business profile (PromoDemoBusinessHours): the "Bio" row, the emoji status next to the name, the hours and
        // location rows, the pinned posts of the "Posts" tab, the shared-media tabs answered without any media message
        public String bio;
        public String emojiStatus;        // a customEmoji name
        public String emojiStatusAlt = "⭐";
        public boolean outgoingRead;      // every message sent to this peer counts as read (check-check) — a chat without history has no read_outbox_max
        public JSONObject businessHours;  // {"timezone": "device"|"<IANA id>", "weekly": [{"day", "open", "close"}]}
        public JSONObject businessLocation; // {"address", "latitude", "longitude"}
        public JSONObject businessIntro;    // {"title", "text", "stickerPath", "emoji"}: the empty chat's intro card
        public JSONObject wallpaper;        // {"patternPath", "colors": ["#rrggbb" ×1-4], "intensity", "rotation"}: the chat's own wallpaper
        public List<Story> posts = new ArrayList<>();
        public List<String> sharedMediaTabs = new ArrayList<>(); // media, files, links, music, voice, gifs
        public String avatarVideoPath;    // animated_userpics: a premium user's video avatar (MP4, square), shown where the app plays one
        public List<String> profilePhotos = new ArrayList<>(); // older profile photos after the current one (the profile's segment strip)

        public String displayName() {
            if (title != null) {
                return title;
            }
            return TextUtils.isEmpty(lastName) ? firstName : firstName + " " + lastName;
        }
    }

    public File file;
    public File dir;
    /** The whole JSON, for the sections of single demos (e.g. "quote", read by PromoDemoQuote). */
    public JSONObject raw;
    public String appLanguage = "en";
    public String languageFile;
    public String themeBase = "Dark Blue";
    public int themeAccent;           // 0 = keep the theme's own accent
    // Optional per-take overrides. Keep the wallpaper and theme presets intact.
    public float glassBlurDp = 18f;
    public String messageTime;
    public boolean hideStickerTime;
    private int controlTint, linkTint, quoteTint, bubbleTint, sentTimeTint, receivedTimeTint;
    private boolean solidBubble;

    /** A solid fill takes priority over Night's gradient only for explicit scene colors. */
    public static int solidOutgoingBubble() {
        PromoDemoProfile profile = PromoDemo.isEnabled() ? PromoDemo.getProfile() : null;
        return profile != null && profile.solidBubble ? profile.bubbleTint : 0;
    }

    private static int color(JSONObject look, String field, int fallback) {
        if (look == null || !look.has(field)) return fallback;
        try {
            return android.graphics.Color.parseColor(look.getString(field));
        } catch (Exception ignored) {
            return fallback;
        }
    }

    private void readLook(JSONObject json) {
        final boolean editor = json.has("aiEditor");
        final JSONObject look = json.optJSONObject("demoLook");
        if (look != null) {
            glassBlurDp = (float) Math.max(7, Math.min(36, look.optDouble("glassBlurDp", glassBlurDp)));
        }
        hideStickerTime = look != null ? look.optBoolean("hideStickerTime", editor) : editor;
        final String clock = editor ? "9:41 PM" : "";
        messageTime = look != null ? look.optString("messageTime", clock) : clock;
        if (messageTime.isEmpty()) messageTime = null;
        // Values measured on the 9:41 PM AI Editor reference. Other scenes inherit their own palette.
        controlTint = color(look, "control", editor ? 0xff4e77e5 : 0);
        linkTint = color(look, "link", editor ? 0xff416bc9 : 0);
        quoteTint = color(look, "quote", linkTint);
        bubbleTint = color(look, "bubble", 0);
        solidBubble = bubbleTint != 0;
        if (!solidBubble && editor) bubbleTint = 0xfffcffdc;
        sentTimeTint = color(look, "outgoingTime", editor ? 0xff909127 : 0);
        receivedTimeTint = color(look, "incomingTime", editor ? 0xff7c7c7c : 0);
    }

    /** Return zero to let the active Android theme or its overlay resolve this key. */
    public int demoColor(int key) {
        if (controlTint != 0 && (key == Theme.key_featuredStickers_addButton ||
                key == Theme.key_featuredStickers_addButton2 || key == Theme.key_chat_messagePanelSend ||
                key == Theme.key_chat_messagePanelVoiceBackground || key == Theme.key_chat_messagePanelCursor ||
                key == Theme.key_radioBackgroundChecked || key == Theme.key_chats_verifiedBackground ||
                key == Theme.key_profile_verifiedBackground || key == Theme.key_windowBackgroundWhiteBlueButton ||
                key == Theme.key_windowBackgroundWhiteBlueIcon)) return controlTint;
        if (linkTint != 0 && (key == Theme.key_chat_messageLinkIn || key == Theme.key_chat_messageLinkOut ||
                key == Theme.key_chat_status || key == Theme.key_windowBackgroundWhiteBlueText ||
                key == Theme.key_windowBackgroundWhiteBlueText2 || key == Theme.key_dialogButton)) return linkTint;
        if (quoteTint != 0 && (key == Theme.key_chat_inReplyLine || key == Theme.key_chat_outReplyLine ||
                key == Theme.key_chat_inReplyNameText || key == Theme.key_chat_outReplyNameText)) return quoteTint;
        if (key == Theme.key_chat_outBubble) return bubbleTint;
        if (key == Theme.key_chat_outTimeText || key == Theme.key_chat_outSentCheck ||
                key == Theme.key_chat_outSentCheckRead) return sentTimeTint;
        if (key == Theme.key_chat_inTimeText) return receivedTimeTint;
        return 0;
    }

    public String networkMode = "fast";
    public int shimmerFadeInMs = 500;
    public float timeScale = 1f;
    public float shimmerSpeed = 1.3f;
    public float shimmerRepeat = 1.2f;
    public int transitionDurationMs = 0;       // 0 = the app's own page-settle timing
    public String transitionEasing = "emphasized";
    public Map<String, List<Step>> scenarios = new HashMap<>();

    /** One autopilot step: swipe (with easing), command, wait or end. */
    public static final class Step {
        public int at;
        public String type = "swipe";
        public float[] from = {0.5f, 0.5f}, to = {0.5f, 0.5f};
        public int durationMs = 300;
        public int holdMs = 0;
        public String easing = "emphasized";
        public String cmd;
        public int variant = 3;
        public String target;      // a named control or text instead of from: quote.start, toolbar.quote, ... (PromoDemoAutopilot)
        public float[] byDp;       // drag: the finger's travel from the target, in dp
        public String toTarget;    // drag: the finger travels until the anchor point reaches this named point
        public String anchor;      // drag: the point that is brought to toTarget (default: target itself)
        public String text;        // type: the text that rolls into the composer
        public int staggerMs = 42; // type: between two characters
    }
    public Peer me = new Peer();
    public List<Peer> peers = new ArrayList<>();
    public List<String> storyOrder = new ArrayList<>();
    public List<String> dialogOrder = new ArrayList<>();
    public Peer saved;

    public static PromoDemoProfile load(File file) throws Exception {
        byte[] data;
        try (InputStream in = new FileInputStream(file)) {
            data = new byte[(int) file.length()];
            int off = 0;
            while (off < data.length) {
                int r = in.read(data, off, data.length - off);
                if (r < 0) break;
                off += r;
            }
        }
        JSONObject json = new JSONObject(new String(data, StandardCharsets.UTF_8));
        PromoDemoProfile p = new PromoDemoProfile();
        p.file = file;
        p.dir = file.getParentFile();
        p.raw = json;
        p.readLook(json);
        p.appLanguage = json.optString("appLanguage", "en");
        p.languageFile = json.optString("languageFile", null);
        JSONObject theme = json.optJSONObject("theme");
        if (theme != null) {
            p.themeBase = theme.optString("base", p.themeBase);
            String accent = theme.optString("accent", "");
            if (!TextUtils.isEmpty(accent)) {
                try {
                    p.themeAccent = (int) Long.parseLong(accent.replace("#", ""), 16) | 0xff000000;
                } catch (Exception ignore) {}
            }
        }
        JSONObject network = json.optJSONObject("network");
        if (network != null) {
            p.networkMode = network.optString("mode", "fast");
            JSONObject shimmer = network.optJSONObject("shimmer");
            if (shimmer != null) {
                p.shimmerFadeInMs = shimmer.optInt("fadeInMs", p.shimmerFadeInMs);
                p.shimmerSpeed = (float) shimmer.optDouble("speed", p.shimmerSpeed);
                p.shimmerRepeat = (float) shimmer.optDouble("repeat", p.shimmerRepeat);
            }
        }
        JSONObject transition = json.optJSONObject("transition");
        if (transition != null) {
            p.transitionDurationMs = transition.optInt("durationMs", 0);
            p.transitionEasing = transition.optString("easing", "emphasized");
        }
        JSONObject capture = json.optJSONObject("capture");
        if (capture != null) {
            p.timeScale = (float) capture.optDouble("timeScale", 1.0);
        }
        JSONObject autopilot = json.optJSONObject("autopilot");
        JSONObject scenarios = autopilot != null ? autopilot.optJSONObject("scenarios") : null;
        if (scenarios != null) {
            for (java.util.Iterator<String> it = scenarios.keys(); it.hasNext(); ) {
                String name = it.next();
                JSONArray arr = scenarios.optJSONArray(name);
                List<Step> steps = new ArrayList<>();
                for (int i = 0; arr != null && i < arr.length(); i++) {
                    JSONObject o = arr.getJSONObject(i);
                    Step st = new Step();
                    st.at = o.optInt("at", 0);
                    st.type = o.optString("type", "swipe");
                    st.durationMs = o.optInt("durationMs", "tap".equals(st.type) ? 60 : 300);
                    st.holdMs = o.optInt("holdMs", 0);
                    st.easing = o.optString("easing", "emphasized");
                    st.cmd = o.has("cmd") ? o.optString("cmd") : null;
                    JSONObject args = o.optJSONObject("args");
                    if (args != null) {
                        st.variant = args.optInt("variant", 3);
                    }
                    st.target = o.has("target") ? o.optString("target") : null;
                    st.toTarget = o.has("toTarget") ? o.optString("toTarget") : null;
                    st.anchor = o.has("anchor") ? o.optString("anchor") : null;
                    st.text = o.has("text") ? o.optString("text") : null;
                    st.staggerMs = o.optInt("staggerMs", 42);
                    JSONArray by = o.optJSONArray("byDp");
                    if (by != null && by.length() == 2) st.byDp = new float[]{(float) by.getDouble(0), (float) by.getDouble(1)};
                    JSONArray f = o.optJSONArray("from"), t = o.optJSONArray("to");
                    if (f != null && f.length() == 2) st.from = new float[]{(float) f.getDouble(0), (float) f.getDouble(1)};
                    if (t != null && t.length() == 2) st.to = new float[]{(float) t.getDouble(0), (float) t.getDouble(1)};
                    steps.add(st);
                }
                p.scenarios.put(name, steps);
            }
        }
        JSONObject me = json.optJSONObject("me");
        if (me != null) {
            p.me = parsePeer(me, "user");
        }
        p.storyOrder = strings(json.optJSONArray("storyOrder"));
        p.dialogOrder = strings(json.optJSONArray("dialogOrder"));
        JSONArray contacts = json.optJSONArray("contacts");
        if (contacts != null) {
            for (int i = 0; i < contacts.length(); i++) {
                p.peers.add(parsePeer(contacts.getJSONObject(i), "user"));
            }
        }
        JSONArray groups = json.optJSONArray("groups");
        if (groups != null) {
            for (int i = 0; i < groups.length(); i++) {
                p.peers.add(parsePeer(groups.getJSONObject(i), "group"));
            }
        }
        JSONArray channels = json.optJSONArray("channels");
        if (channels != null) {
            for (int i = 0; i < channels.length(); i++) {
                p.peers.add(parsePeer(channels.getJSONObject(i), "channel"));
            }
        }
        JSONObject savedMessages = json.optJSONObject("savedMessages");
        if (savedMessages != null) {
            p.saved = parsePeer(savedMessages, "saved");
            p.saved.title = "Saved Messages"; // display name is taken from the app's localization
        }
        return p;
    }

    private static List<String> strings(JSONArray arr) {
        List<String> out = new ArrayList<>();
        if (arr != null) {
            for (int i = 0; i < arr.length(); i++) {
                out.add(arr.optString(i));
            }
        }
        return out;
    }

    private static Peer parsePeer(JSONObject o, String kind) throws Exception {
        Peer p = new Peer();
        p.kind = kind;
        p.raw = o;
        p.firstName = o.optString("firstName", "");
        p.lastName = o.optString("lastName", "");
        p.title = o.has("title") ? o.optString("title") : null;
        p.username = o.has("username") ? o.optString("username") : null;
        p.phone = o.optString("phone", "");
        p.avatarPath = o.has("avatarPath") ? o.optString("avatarPath") : null;
        p.emoji = o.has("emoji") ? o.optString("emoji") : null;
        p.premium = o.optBoolean("premium", false);
        p.verified = o.optBoolean("verified", false);
        p.contact = o.optBoolean("contact", true);
        p.pinned = o.optBoolean("pinned", false);
        p.muted = o.optBoolean("muted", false);
        p.archived = o.optBoolean("archived", false);
        p.isOnline = o.optBoolean("isOnline", false);
        p.lastSeen = o.has("lastSeen") ? o.optString("lastSeen") : null;
        p.unread = o.optInt("unread", 0);
        p.memberCount = o.has("memberCount") ? o.optInt("memberCount") : o.optInt("subscriberCount", 0);
        p.members = strings(o.optJSONArray("members"));
        JSONArray stories = o.optJSONArray("stories");
        if (stories != null) {
            for (int i = 0; i < stories.length(); i++) {
                p.stories.add(parseStory(stories.getJSONObject(i), "video"));
            }
        }
        p.bio = o.has("bio") ? o.optString("bio") : null;
        p.emojiStatus = o.has("emojiStatus") ? o.optString("emojiStatus") : null;
        p.emojiStatusAlt = o.optString("emojiStatusAlt", "⭐");
        p.outgoingRead = o.optBoolean("outgoingRead", false);
        p.businessHours = o.optJSONObject("businessHours");
        p.businessLocation = o.optJSONObject("businessLocation");
        p.businessIntro = o.optJSONObject("businessIntro");
        p.wallpaper = o.optJSONObject("wallpaper");
        JSONArray posts = o.optJSONArray("posts");
        if (posts != null) {
            for (int i = 0; i < posts.length(); i++) {
                p.posts.add(parseStory(posts.getJSONObject(i), "photo"));
            }
        }
        p.sharedMediaTabs = strings(o.optJSONArray("sharedMediaTabs"));
        p.avatarVideoPath = o.has("avatarVideoPath") ? o.optString("avatarVideoPath") : null;
        p.profilePhotos = strings(o.optJSONArray("profilePhotos"));
        JSONArray messages = o.optJSONArray("messages");
        if (messages != null) {
            for (int i = 0; i < messages.length(); i++) {
                JSONObject m = messages.getJSONObject(i);
                Message msg = new Message();
                msg.incoming = m.optBoolean("incoming", kind.equals("channel") || m.has("from"));
                msg.read = m.optBoolean("read", false);
                msg.text = m.optString("text", "");
                msg.from = m.has("from") ? m.optString("from") : null;
                msg.time = m.has("time") ? m.optString("time") : null;
                msg.weekday = m.has("weekday") ? m.optString("weekday") : null;
                msg.age = m.optLong("age", 0);
                msg.daysAgo = m.optInt("daysAgo", 0);
                msg.views = m.optInt("views", 0);
                msg.markdownPath = m.has("markdownPath") ? m.optString("markdownPath") : null;
                msg.media = m.optJSONObject("media");
                msg.replyTo = m.optInt("replyTo", -1);
                msg.raw = m;
                msg.date = resolveDate(msg);
                final JSONArray album = msg.media != null && "album".equals(msg.media.optString("type")) ? msg.media.optJSONArray("paths") : null;
                if (album != null && album.length() > 0) {
                    // saved_tags: an album = one photo message per path, grouped (the caption on the first)
                    final long groupedId = 0x5a1b_0000_0000L + (long) i * 1000 + p.messages.size();
                    for (int j = 0; j < album.length(); j++) {
                        final Message part = new Message();
                        part.incoming = msg.incoming;
                        part.read = msg.read;
                        part.text = j == 0 ? msg.text : "";
                        part.from = msg.from;
                        part.time = msg.time;
                        part.weekday = msg.weekday;
                        part.age = msg.age;
                        part.daysAgo = msg.daysAgo;
                        part.date = msg.date;
                        part.media = new JSONObject().put("type", "photo").put("path", album.getString(j));
                        part.raw = new JSONObject(m.toString()).put("groupedId", groupedId);
                        p.messages.add(part);
                    }
                    continue;
                }
                p.messages.add(msg);
            }
        }
        return p;
    }

    /** One story / post entry: {"type" (video | photo), "path", "duration", "width", "height", "caption", "time", "strippedThumb"}. */
    private static Story parseStory(JSONObject s, String defaultType) {
        Story story = new Story();
        story.type = s.optString("type", defaultType);
        story.path = s.optString("path", null);
        story.duration = s.optDouble("duration", 0);
        story.width = s.optInt("width", 1080);
        story.height = s.optInt("height", 1920);
        story.caption = s.optString("caption", "");
        story.time = s.has("time") ? s.optString("time") : null;
        Message when = new Message();
        when.time = story.time;
        when.weekday = s.has("weekday") ? s.optString("weekday") : null;
        when.age = story.time == null ? 3600 : 0;
        story.date = resolveDate(when);
        String stripped = s.optString("strippedThumb", null);
        if (!TextUtils.isEmpty(stripped)) {
            story.strippedThumb = Base64.decode(stripped, Base64.DEFAULT);
        }
        return story;
    }

    /** "9:41 PM" or "21:41[:ss]" today (optionally on the most recent given weekday), or now - age. */
    static int resolveDate(Message m) {
        long now = System.currentTimeMillis();
        if (m.age > 0) {
            return (int) (now / 1000 - m.age);
        }
        Calendar c = Calendar.getInstance();
        c.setTimeInMillis(now);
        c.set(Calendar.SECOND, 59);
        c.set(Calendar.MILLISECOND, 0);
        if (m.time != null) {
            String t = m.time.trim().toUpperCase(Locale.US);
            boolean pm = t.endsWith("PM"), am = t.endsWith("AM");
            t = t.replace("PM", "").replace("AM", "").trim();
            String[] parts = t.split(":");
            int h = Integer.parseInt(parts[0].trim());
            int min = parts.length > 1 ? Integer.parseInt(parts[1].trim()) : 0;
            int sec = parts.length > 2 ? Integer.parseInt(parts[2].trim()) : 59;
            if (pm && h < 12) h += 12;
            if (am && h == 12) h = 0;
            c.set(Calendar.HOUR_OF_DAY, h);
            c.set(Calendar.MINUTE, min);
            c.set(Calendar.SECOND, sec);
        }
        if (m.weekday != null) {
            String[] names = {"SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"};
            String w = m.weekday.trim().toUpperCase(Locale.US).substring(0, 3);
            int target = -1;
            for (int i = 0; i < names.length; i++) {
                if (names[i].equals(w)) target = i + 1;
            }
            if (target > 0) {
                int guard = 0;
                do {
                    c.add(Calendar.DAY_OF_YEAR, -1);
                } while (c.get(Calendar.DAY_OF_WEEK) != target && ++guard < 8);
            }
        }
        if (m.daysAgo > 0) {
            c.add(Calendar.DAY_OF_YEAR, -m.daysAgo);
        }
        return (int) (c.getTimeInMillis() / 1000);
    }

    public Peer findPeer(String name) {
        if (name == null) {
            return null;
        }
        if (me != null && name.equals(me.displayName())) {
            return me;
        }
        for (Peer p : peers) {
            if (name.equals(p.displayName()) || name.equals(p.firstName)) {
                return p;
            }
        }
        return null;
    }

    public File resolve(String relPath) {
        if (relPath == null) {
            return null;
        }
        File f = new File(relPath);
        if (f.isAbsolute()) {
            return f;
        }
        return new File(dir, relPath);
    }
}

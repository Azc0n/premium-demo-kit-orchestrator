package org.telegram.messenger.promodemo;

import android.graphics.RectF;
import android.text.TextUtils;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewParent;
import android.widget.TextView;

import androidx.recyclerview.widget.RecyclerView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.DialogObject;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.messenger.UserObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.SimpleActionBar;
import org.telegram.ui.Business.ProfileHoursCell;
import org.telegram.ui.Business.ProfileLocationCell;
import org.telegram.ui.Cells.ChatMessageCell;
import org.telegram.ui.Cells.DialogCell;
import org.telegram.ui.Cells.TextCell;
import org.telegram.ui.Cells.TextDetailCell;
import org.telegram.ui.Cells.TextSettingsCell;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.ChatActivityEnterView;
import org.telegram.ui.Components.FilterTabsView;
import org.telegram.ui.Components.ProfileActionsView;
import org.telegram.ui.Components.Reactions.ReactionsLayoutInBubble;
import org.telegram.ui.Components.ReactionsContainerLayout;
import org.telegram.ui.Components.RecyclerListView;
import org.telegram.ui.DialogsActivity;
import org.telegram.ui.LaunchActivity;
import org.telegram.ui.MainTabsActivity;
import org.telegram.ui.ProfileActivity;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * The script schema's named targets (pipeline/docs/script-schema.md), resolved live on the UI thread on the app's own
 * views, in any window ({@link PromoDemoWindows}: popups, bottom sheets, dialogs):
 * <pre>
 * chatList.row:&lt;title&gt; · chatList.folder:&lt;name&gt; · chatList.newMessage · chatList.search
 * chat.message[n] (0 = newest) · chat.message:&lt;text prefix&gt; · chat.message[n].reactionButton:&lt;emoji&gt;
 * composer.input/send/attach/sticker/emoji/mic
 * contextMenu.item:&lt;title&gt; · reactions.item:&lt;emoji&gt; · reactions.expand
 * nav.back/title/button:&lt;label&gt;/avatar
 * profile.row:&lt;title&gt;(.chevron|.value|.thumbnail) · profile.tab:&lt;name&gt; · profile.avatar · profile.action:&lt;label&gt;
 * settings.row:&lt;title&gt;(.chevron|.value) · sheet.button:&lt;label&gt; · sheet.row:&lt;title&gt; · alert.button:&lt;label&gt;
 * x,y (dp of the 402x874 screen)
 * </pre>
 * A label may be an Android string key prefixed with "@" ({@code contextMenu.item:@Reply}): it is resolved through
 * the app's own localization, so one script serves every language. A target that is not on screen throws
 * {@link NotFound} with the reason; the runner logs it and the take fails.
 */
public final class PromoDemoTargets {

    /** A target that could not be resolved (the message says why). */
    public static final class NotFound extends RuntimeException {
        NotFound(String message) {
            super(message);
        }
    }

    private static final Pattern NAME = Pattern.compile("^([A-Za-z]+)\\.([A-Za-z]+)(?:\\[(\\d+)])?(?::(.*?))?(?:\\.(chevron|value|thumbnail|avatar|transcribe|fileButton|mediaButton))?(?:\\.reactionButton:(.+))?$");
    private static final Pattern XY = Pattern.compile("^\\s*(-?\\d+(?:\\.\\d+)?)\\s*,\\s*(-?\\d+(?:\\.\\d+)?)\\s*$");

    private PromoDemoTargets() {}

    /** Resolves a target name on the UI thread (call from there). Never returns null: throws {@link NotFound}. */
    public static PromoDemoAutopilot.Point resolveOnUi(String target) {
        if (target == null) {
            throw new NotFound("no target");
        }
        final Matcher xy = XY.matcher(target);
        if (xy.matches()) {
            final View decor = LaunchActivity.instance != null ? LaunchActivity.instance.getWindow().getDecorView() : null;
            return new PromoDemoAutopilot.Point(AndroidUtilities.dpf2(Float.parseFloat(xy.group(1))), AndroidUtilities.dpf2(Float.parseFloat(xy.group(2))), decor);
        }
        final Matcher m = NAME.matcher(target);
        if (!m.matches()) {
            throw new NotFound("malformed target '" + target + "'");
        }
        final String family = m.group(1), element = m.group(2);
        final int index = m.group(3) != null ? Integer.parseInt(m.group(3)) : -1;
        final String label = m.group(4) != null ? label(m.group(4)) : null;
        final String part = m.group(5);
        final String reaction = m.group(6);
        switch (family) {
            case "chatList":
                return chatList(element, label, part, target);
            case "chat":
                return chat(element, index, label, reaction, part, target);
            case "composer":
                return composer(element, target);
            case "contextMenu":
                return contextMenu(element, label, target);
            case "reactions":
                return reactions(element, label, target);
            case "studio":
                return PromoDemoPeerColors.target(element, label, target); // peer_colors: the colour studio
            case "gift":
                return PromoDemoGifts.target(element, label, target); // gifts: a gift tile on screen
            case "status": {
                // emoji_status: the status picker — item:<customEmoji name> (a default status), tile:<pack title>/<n>
                final org.telegram.ui.SelectAnimatedEmojiDialog d = org.telegram.ui.SelectAnimatedEmojiDialog.promoDemoLast != null
                        ? org.telegram.ui.SelectAnimatedEmojiDialog.promoDemoLast.get() : null;
                if (d == null || label == null) {
                    throw new NotFound(target + ": no emoji status picker");
                }
                View v = null;
                if ("tile".equals(element) && label.lastIndexOf('/') > 0) {
                    final int slash = label.lastIndexOf('/');
                    v = d.promoDemoSectionItem(label.substring(0, slash), Integer.parseInt(label.substring(slash + 1).trim()));
                } else if ("item".equals(element)) {
                    final PromoDemoSeeder seeder = PromoDemo.getSeeder();
                    final TLRPC.Document doc = seeder != null ? seeder.customEmoji(label, "⭐") : null;
                    v = doc != null ? d.promoDemoItem(doc.id) : null;
                }
                if (!visible(v)) {
                    throw new NotFound(target + ": not in view in the status picker; visible: " + d.promoDemoVisibleIds());
                }
                return center(v);
            }
            case "searchTags":
                return searchTags(element, label, target);
            case "sendMenu":
                return sendMenu(element, target);
            case "effectPicker":
                return effectPicker(element, index, label, target);
            case "nav":
                return nav(element, label, target);
            case "profile":
                return profile(element, label, part, target);
            case "settings":
                return settings(element, label, part, target);
            case "sheet":
                return sheet(element, label, part, target);
            case "emoji":
                return emoji(element, label, target);
            case "alert":
                return alert(element, label, target);
            case "web":
                return web(element, label, target);
            case "chatbots":
                return chatbots(element, target);
            case "mentions":
                return mentions(element, label, target);
            case "notification":
                // translations: the demo's in-app notification card (PromoDemoBanner)
                if (!"banner".equals(element) || !visible(PromoDemoBanner.view())) {
                    throw new NotFound(target + ": no notification banner on screen");
                }
                return center(PromoDemoBanner.view());
            case "preview": {
                // wallpapers: the wallpaper preview's day/night button, its dimming slider at a value, its apply buttons
                final org.telegram.ui.ThemePreviewActivity pv = org.telegram.ui.ThemePreviewActivity.promoDemoCurrent != null ? org.telegram.ui.ThemePreviewActivity.promoDemoCurrent.get() : null;
                if (pv == null) {
                    throw new NotFound(target + ": no wallpaper preview on screen");
                }
                if ("dimming".equals(element)) {
                    final float[] c = pv.promoDemoDimmingPoint(label != null ? Float.parseFloat(label) : 0.5f);
                    if (c == null) {
                        throw new NotFound(target + ": the dimming slider is not shown");
                    }
                    return new PromoDemoAutopilot.Point(c[0], c[1], pv.getFragmentView().getRootView());
                }
                final View v = "dayNight".equals(element) ? pv.promoDemoDayNight() : "applyForBoth".equals(element) ? pv.promoDemoApply(true) : "applyForMe".equals(element) ? pv.promoDemoApply(false) : null;
                if (!visible(v)) {
                    throw new NotFound(target + ": no preview control '" + element + "' on screen");
                }
                return center(v);
            }
            case "editor": {
                // rich_formatting: the article editor's toolbar buttons and Send
                final View v = PromoDemoRichEditor.target(element, label);
                if (!visible(v)) {
                    throw new NotFound(target + ": no such editor control on screen");
                }
                return center(v);
            }
            case "keyboard":
                throw new NotFound(target + ": the Android demo runs with a hardware keyboard (no soft keyboard on screen); use a 'type' beat");
            default:
                throw new NotFound("unknown target family '" + family + "' in '" + target + "'");
        }
    }

    // ---------------------------------------------------------------- families

    /**
     * business_links: an element of the web page in the in-app browser — {@code web.button} (the page's {@code #cta}) or
     * {@code web.button:<css selector>} — by the page's own getBoundingClientRect (CSS px, scaled to the WebView's
     * width). The touch goes to the WebView's window.
     */
    /** CSS rects of the page's elements by selector (left, top, width, height, innerWidth), measured ahead. */
    private static final java.util.Map<String, float[]> webRects = new java.util.concurrent.ConcurrentHashMap<>();

    /** Measures `selector` on the page on screen (any thread; the answer arrives later on the UI thread). */
    static void measureWeb(String selector) {
        AndroidUtilities.runOnUIThread(() -> {
            final android.webkit.WebView wv = currentWebView();
            if (wv == null) {
                return;
            }
            wv.evaluateJavascript("(function(){var e=document.querySelector(" + org.json.JSONObject.quote(selector) + ");if(!e)return '';"
                    + "var b=e.getBoundingClientRect();return b.left+','+b.top+','+b.width+','+b.height+','+window.innerWidth;})()", v -> {
                final String[] f = v != null ? v.replace("\"", "").split(",") : new String[0];
                if (f.length >= 5) {
                    try {
                        webRects.put(selector, new float[]{Float.parseFloat(f[0]), Float.parseFloat(f[1]), Float.parseFloat(f[2]), Float.parseFloat(f[3]), Float.parseFloat(f[4])});
                    } catch (NumberFormatException ignore) {
                    }
                }
            });
        });
    }

    /**
     * business_links: an element of the web page in the in-app browser — {@code web.button} (the page's {@code #cta}) or
     * {@code web.element:<css selector>} — at its getBoundingClientRect (CSS px, scaled to the WebView's width), measured
     * ahead by {@link #measureWeb} (the script's webEval measures #cta; a JavaScript answer cannot be awaited on the UI
     * thread this runs on). The touch goes to the WebView's window.
     */
    private static PromoDemoAutopilot.Point web(String element, String label, String target) {
        if (!"button".equals(element) && !"element".equals(element)) {
            throw new NotFound(target + ": web.button or web.element:<selector>");
        }
        final String selector = label != null ? label : "#cta";
        final android.webkit.WebView wv = currentWebView();
        if (wv == null) {
            throw new NotFound(target + ": no web page on screen");
        }
        final float[] r = webRects.get(selector);
        if (r == null) {
            measureWeb(selector);
            throw new NotFound(target + ": '" + selector + "' not measured yet (run webEval first)");
        }
        final int[] p = new int[2];
        wv.getLocationInWindow(p);
        final float scale = r[4] > 0 ? wv.getWidth() / r[4] : AndroidUtilities.density;
        return new PromoDemoAutopilot.Point(p[0] + (r[0] + r[2] / 2f) * scale, p[1] + (r[1] + r[3] / 2f) * scale, wv.getRootView());
    }

    /** The in-app browser's page on screen (UI thread), or null. */
    static android.webkit.WebView currentWebView() {
        return findWebView(LaunchActivity.instance != null ? LaunchActivity.instance.getWindow().getDecorView() : null);
    }

    private static android.webkit.WebView findWebView(View v) {
        if (v == null || v.getVisibility() != View.VISIBLE) {
            return null;
        }
        if (v instanceof android.webkit.WebView && v.isShown() && v.getWidth() > 0) {
            return (android.webkit.WebView) v;
        }
        if (v instanceof android.view.ViewGroup) {
            final android.view.ViewGroup g = (android.view.ViewGroup) v;
            for (int i = g.getChildCount() - 1; i >= 0; i--) {
                final android.webkit.WebView found = findWebView(g.getChildAt(i));
                if (found != null) {
                    return found;
                }
            }
        }
        return null;
    }

    private static PromoDemoAutopilot.Point chatList(String element, String label, String part, String target) {
        final DialogsActivity dialogs = dialogs();
        if (dialogs == null) {
            throw new NotFound(target + ": the chat list is not on screen (" + screen() + ")");
        }
        switch (element) {
            case "row": {
                final RecyclerListView list = dialogs.promoDemoListView();
                if (list == null) {
                    throw new NotFound(target + ": the chat list has no list view yet");
                }
                final ArrayList<String> seen = new ArrayList<>();
                for (int i = 0; i < list.getChildCount(); i++) {
                    final View child = list.getChildAt(i);
                    if (child instanceof DialogCell && visible(child)) {
                        final String title = dialogTitle((DialogCell) child);
                        seen.add(title);
                        if (same(title, label)) {
                            if ("avatar".equals(part)) {
                                // the row's avatar centre (animated_userpics: the finger on the video avatar)
                                final DialogCell cell = (DialogCell) child;
                                final int[] loc = new int[2];
                                cell.getLocationInWindow(loc);
                                return new PromoDemoAutopilot.Point(loc[0] + cell.avatarImage.getCenterX(), loc[1] + cell.avatarImage.getCenterY(), cell.getRootView());
                            }
                            return center(child);
                        }
                    }
                }
                throw new NotFound(target + ": no row titled '" + label + "' on screen; rows: " + seen);
            }
            case "folder": {
                final FilterTabsView tabs = dialogs.promoDemoFilterTabsView();
                if (tabs == null || !visible(tabs) || tabs.getListView() == null) {
                    throw new NotFound(target + ": no folder tabs on screen");
                }
                final ArrayList<String> seen = new ArrayList<>();
                for (int i = 0; i < tabs.getListView().getChildCount(); i++) {
                    final View child = tabs.getListView().getChildAt(i);
                    if (child instanceof FilterTabsView.TabView && visible(child)) {
                        final FilterTabsView.Tab tab = ((FilterTabsView.TabView) child).promoDemoTab();
                        final String title = tab != null ? String.valueOf(tab.title) : "";
                        seen.add(title);
                        if (same(title, label) || (tab != null && tab.isDefault && same(LocaleController.getString(R.string.FilterAllChats), label))) {
                            return center(child);
                        }
                    }
                }
                throw new NotFound(target + ": no folder tab '" + label + "'; tabs: " + seen);
            }
            case "newMessage": {
                final View b = dialogs.promoDemoNewMessageButton();
                if (!visible(b)) {
                    throw new NotFound(target + ": the new-message button is not visible");
                }
                return center(b);
            }
            case "search": {
                // 13.x: the "Search Chats" field under the title; older layouts: the action bar's search item
                final View field = dialogs.promoDemoSearchField();
                if (visible(field)) {
                    return center(field);
                }
                final View item = dialogs.searchItem;
                if (visible(item)) {
                    return center(item);
                }
                final View found = dialogs.getFragmentView() != null
                        ? findByText(rootsOf(dialogs.getFragmentView()), LocaleController.getString(R.string.SearchChats), true) : null;
                if (found == null) {
                    throw new NotFound(target + ": no search field visible on the chat list");
                }
                return center(clickTarget(found));
            }
        }
        throw new NotFound("unknown chatList element in '" + target + "'");
    }

    private static PromoDemoAutopilot.Point chat(String element, int index, String label, String reaction, String part, String target) {
        final ChatActivity chat = chat();
        if (chat == null) {
            throw new NotFound(target + ": no chat is open (" + screen() + ")");
        }
        if ("adClose".equals(element)) {
            // no_ads: the sponsored message's side ✕ (a button drawn outside the bubble)
            final RecyclerView list = chat.getChatListView();
            for (int i = 0; list != null && i < list.getChildCount(); i++) {
                final View child = list.getChildAt(i);
                if (child instanceof org.telegram.ui.Cells.ChatMessageCell) {
                    final org.telegram.ui.Cells.ChatMessageCell cell = (org.telegram.ui.Cells.ChatMessageCell) child;
                    final float[] c = cell.getMessageObject() != null && cell.getMessageObject().isSponsored() ? cell.promoDemoSponsoredCloseCenter() : null;
                    if (c != null) {
                        final int[] loc = new int[2];
                        cell.getLocationInWindow(loc);
                        return new PromoDemoAutopilot.Point(loc[0] + c[0], loc[1] + c[1], cell.getRootView());
                    }
                }
            }
            throw new NotFound(target + ": no sponsored message with a side ✕ on screen");
        }
        if ("botPause".equals(element)) {
            // business_bots: the Stop / Start pill of the "bot manages this chat" panel
            final org.telegram.ui.Business.BusinessBotButton panel = chat.promoDemoBizBotButton();
            final View pill = panel != null ? panel.promoDemoPauseButton() : null;
            if (!visible(pill)) {
                throw new NotFound(target + ": no bot panel in the chat");
            }
            return center(pill);
        }
        if ("translateBar".equals(element) || "translateMenu".equals(element)) {
            // translations: the translate bar's label / its sliders button
            final org.telegram.ui.Components.TranslateButton bar = chat.promoDemoTranslateButton();
            final View v = bar == null ? null : "translateBar".equals(element) ? bar.promoDemoTextView() : bar.promoDemoMenuView();
            if (!visible(v)) {
                throw new NotFound(target + ": no translate bar in the chat");
            }
            return center(v);
        }
        if ("callPanel".equals(element)) {
            // emoji_status (DECISIONS 60): the "Video Chat · N participants · Join" bar's Join pill
            final View join = PromoDemoVideoChat.joinButton(chat);
            if (!visible(join)) {
                throw new NotFound(target + ": no video chat bar with a Join button in the chat");
            }
            return center(join);
        }
        if (!"message".equals(element)) {
            throw new NotFound("unknown chat element in '" + target + "'");
        }
        final MessageObject message = message(chat, index, label, target);
        final ChatMessageCell cell = cellOf(chat, message);
        if (cell == null) {
            throw new NotFound(target + ": message " + message.getId() + " (\"" + brief(message) + "\") is not on screen");
        }
        final int[] loc = new int[2];
        cell.getLocationInWindow(loc);
        if (reaction != null) {
            final ReactionsLayoutInBubble layout = cell.reactionsLayoutInBubble;
            final ArrayList<String> seen = new ArrayList<>();
            if (layout != null) {
                for (ReactionsLayoutInBubble.ReactionButton b : layout.reactionButtons) {
                    final String key = reactionKey(b.reaction);
                    seen.add(key);
                    if (key.equals(reaction.trim()) || key.equals(PromoDemoReactions.key(reaction))) {
                        return new PromoDemoAutopilot.Point(loc[0] + layout.x + b.x + b.width / 2f, loc[1] + layout.y + b.y + b.height / 2f, cell.getRootView());
                    }
                }
            }
            throw new NotFound(target + ": no reaction button '" + reaction + "' on the message; buttons: " + seen);
        }
        if ("fileButton".equals(part) || "mediaButton".equals(part)) {
            // faster_download: a file bubble's round download button (its radial progress) / a video's chip button (the
            // small download icon in the duration chip; the centre button when the chip has none)
            android.graphics.RectF r = "mediaButton".equals(part) ? cell.promoDemoVideoButtonRect() : new android.graphics.RectF();
            if (r.isEmpty() && cell.getRadialProgress() != null) {
                r = new android.graphics.RectF(cell.getRadialProgress().getProgressRect());
            }
            if (r.isEmpty()) {
                throw new NotFound(target + ": the message has no download button");
            }
            return new PromoDemoAutopilot.Point(loc[0] + r.centerX(), loc[1] + r.centerY(), cell.getRootView());
        }
        if ("transcribe".equals(part)) {
            // voice_to_text: the voice / round message's "→A" transcribe button (its bounds in the cell)
            final android.graphics.Rect b = cell.transcribeButton != null ? cell.transcribeButton.promoDemoBounds() : null;
            if (b == null || b.isEmpty()) {
                throw new NotFound(target + ": the message has no transcribe button");
            }
            return new PromoDemoAutopilot.Point(loc[0] + b.exactCenterX(), loc[1] + b.exactCenterY(), cell.getRootView());
        }
        final float x = (cell.getBackgroundDrawableLeft() + cell.getBackgroundDrawableRight()) / 2f;
        final float y = (cell.getBackgroundDrawableTop() + cell.getBackgroundDrawableBottom()) / 2f;
        return new PromoDemoAutopilot.Point(loc[0] + x, loc[1] + y, cell.getRootView());
    }

    private static PromoDemoAutopilot.Point composer(String element, String target) {
        final ChatActivity chat = chat();
        final ChatActivityEnterView enter = chat != null ? chat.getChatActivityEnterView() : null;
        if (enter == null) {
            throw new NotFound(target + ": no composer on screen (" + screen() + ")");
        }
        final View v;
        switch (element) {
            case "input":
                v = enter.getEditField();
                break;
            case "send": {
                // the round button at the view's right end (the view is wider; a tap left of the circle does nothing)
                final View send = enter.getSendButton();
                if (!visible(send)) {
                    throw new NotFound(target + ": the send button is not visible");
                }
                final float[] c = centerInWindow(send);
                return new PromoDemoAutopilot.Point(c[0] + send.getWidth() / 2f - send.getHeight() / 2f, c[1], send.getRootView());
            }
            case "done": {
                // business_links: the ✓ of a link's preset editor (the send button is GONE there)
                final View done = enter.promoDemoDoneButton();
                if (!visible(done)) {
                    throw new NotFound(target + ": the done button is not visible");
                }
                final float[] c = centerInWindow(done);
                return new PromoDemoAutopilot.Point(c[0], c[1], done.getRootView());
            }
            case "attach":
                // more_upload: with a long draft the paperclip moves to the side island
                v = !visible(enter.getAttachButton()) && chat.promoDemoSideAttachButton() != null ? chat.promoDemoSideAttachButton() : enter.getAttachButton();
                break;
            case "sticker":
            case "emoji":
                v = enter.getEmojiButton(); // Android: one button opens the emoji / stickers / GIF panel
                break;
            case "mic":
                v = enter.getAudioVideoButtonContainer();
                break;
            case "ai":
                v = enter.promoDemoAiButton(); // ai_compose: the ✨ button (shown from the field's third line)
                break;
            case "expand":
                v = enter.promoDemoRichButton(); // rich_formatting: the Rich Editor button (shown from the field's third line)
                break;
            default:
                throw new NotFound("unknown composer element in '" + target + "'");
        }
        if (!visible(v)) {
            throw new NotFound(target + ": the control is not visible");
        }
        return center(v);
    }

    /** A row of the open popup by its label ("@Key" allowed), or null (pm_noforwards). */
    static View menuRow(String raw) {
        final String label = label(raw);
        View found = findByText(PromoDemoWindows.popupRoots(), label, false);
        if (found == null) {
            found = findByText(PromoDemoWindows.roots(), label, false);
        }
        return found != null ? clickTarget(found) : null;
    }

    private static PromoDemoAutopilot.Point contextMenu(String element, String label, String target) {
        if (!"item".equals(element)) {
            throw new NotFound("unknown contextMenu element in '" + target + "'");
        }
        final List<View> popups = PromoDemoWindows.popupRoots();
        View found = findByText(popups, label, false);
        if (found == null) {
            found = findByText(PromoDemoWindows.roots(), label, false);
        }
        if (found == null) {
            throw new NotFound(target + ": no menu item '" + label + "' on screen; popups open: " + popups.size() + "; texts: " + textsOf(popups));
        }
        return center(clickTarget(found));
    }

    private static PromoDemoAutopilot.Point reactions(String element, String label, String target) {
        if ("tile".equals(element) && label != null) {
            // infinite_reactions: a custom emoji of the expanded reaction panel, tile:<shortName>/<n> (an installed pack's item)
            final org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow w = org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow.promoDemoCurrent != null
                    ? org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow.promoDemoCurrent.get() : null;
            // the panel's section titled <title>, item n (1-based, by position: the cached sets' ids differ per launch)
            final int slash = label.lastIndexOf('/');
            final View v = slash > 0 && w != null && w.getSelectAnimatedEmojiDialog() != null
                    ? w.getSelectAnimatedEmojiDialog().promoDemoSectionItem(label.substring(0, slash), Integer.parseInt(label.substring(slash + 1).trim())) : null;
            final TLRPC.Document doc = null;
            if (!visible(v)) {
                throw new NotFound(target + ": the item " + (doc != null ? doc.id : 0) + " is not in view in the reaction panel; visible: " + (w != null && w.getSelectAnimatedEmojiDialog() != null ? w.getSelectAnimatedEmojiDialog().promoDemoVisibleIds() : "no panel"));
            }
            return center(v);
        }
        final ArrayList<View> roots = new ArrayList<>(PromoDemoWindows.popupRoots());
        for (View r : PromoDemoWindows.roots()) {
            if (!roots.contains(r)) {
                roots.add(r);
            }
        }
        ReactionsContainerLayout layout = null;
        for (View root : roots) {
            final List<View> found = new ArrayList<>();
            collect(root, found, v -> v instanceof ReactionsContainerLayout);
            if (!found.isEmpty()) {
                layout = (ReactionsContainerLayout) found.get(0);
                break;
            }
        }
        if (layout == null) {
            throw new NotFound(target + ": no reactions bar on screen");
        }
        if ("expand".equals(element)) {
            View v = layout.promoDemoExpandView();
            if (!visible(v)) {
                v = layout.nextRecentReaction;
            }
            if (!visible(v)) {
                throw new NotFound(target + ": the reactions bar has no expand button visible");
            }
            return center(v);
        }
        if ("barEnd".equals(element)) {
            // infinite_reactions: the bar's last visible reaction (the pull-to-expand drag starts there)
            View last = null;
            for (int i = 0; i < layout.recyclerListView.getChildCount(); i++) {
                final View child = layout.recyclerListView.getChildAt(i);
                if (child instanceof ReactionsContainerLayout.ReactionHolderView && visible(child) && (last == null || child.getX() > last.getX())) {
                    last = child;
                }
            }
            if (last == null) {
                throw new NotFound(target + ": the reactions bar shows no reaction");
            }
            return center(last);
        }
        if (!"item".equals(element)) {
            throw new NotFound("unknown reactions element in '" + target + "'");
        }
        final ArrayList<String> seen = new ArrayList<>();
        for (int i = 0; i < layout.recyclerListView.getChildCount(); i++) {
            final View child = layout.recyclerListView.getChildAt(i);
            if (child instanceof ReactionsContainerLayout.ReactionHolderView && visible(child)) {
                final ReactionsLayoutInBubble.VisibleReaction vr = ((ReactionsContainerLayout.ReactionHolderView) child).currentReaction;
                final String key = reactionKey(vr);
                final String alt = reactionAlt(vr);
                seen.add(alt != null ? alt : key);
                if (key.equals(label) || (alt != null && label != null && alt.replace("\uFE0F", "").equals(label.replace("\uFE0F", "")))) {
                    return center(child);
                }
            }
        }
        throw new NotFound(target + ": no reaction '" + label + "' in the bar; reactions: " + seen);
    }

    /** effects: the send preview (long press on Send) — send = its own Send button. */
    private static PromoDemoAutopilot.Point sendMenu(String element, String target) {
        final org.telegram.ui.MessageSendPreview preview = PromoDemoWindows.topOwner(org.telegram.ui.MessageSendPreview.class);
        if (preview == null || !preview.isShowing()) {
            throw new NotFound(target + ": no send preview on screen");
        }
        if ("send".equals(element)) {
            final View v = preview.promoDemoSendButton();
            if (!visible(v)) {
                throw new NotFound(target + ": the preview's Send button is not visible");
            }
            // the expanded picker lays a full-window "tap outside to close" layer over the preview, so a touch there
            // would only close the picker (the app's own two taps); the touch goes to the button itself (its own
            // coordinates: the logged ring stays on the button), one tap sends as in the old clip
            // the button reacts on its drawn circle only, at its right end (as composer.send: right - height / 2)
            return new PromoDemoAutopilot.Point(v.getWidth() - v.getHeight() / 2f, v.getHeight() / 2f, v);
        }
        throw new NotFound("unknown sendMenu element in '" + target + "' (send)");
    }

    /**
     * effects: the expanded effect picker (the effect bar's chevron) — item:&lt;emoji&gt; an emoji effect's cell,
     * sticker[n] the n-th sticker effect of the profile's manifest (0-based) under "Message Effects".
     */
    private static PromoDemoAutopilot.Point effectPicker(String element, int index, String label, String target) {
        final org.telegram.ui.SelectAnimatedEmojiDialog dialog = effectPickerDialog();
        if (dialog == null || dialog.emojiGridView == null) {
            throw new NotFound(target + ": no effect picker on screen");
        }
        final long stickerId = "sticker".equals(element) ? PromoDemoMessageEffects.effectId("sticker:" + Math.max(0, index)) : 0;
        if (!"item".equals(element) && !"sticker".equals(element)) {
            throw new NotFound("unknown effectPicker element in '" + target + "' (item:<emoji>, sticker[n])");
        }
        final ArrayList<String> seen = new ArrayList<>();
        final RecyclerView grid = dialog.emojiGridView;
        final android.graphics.Rect gridBox = new android.graphics.Rect();
        grid.getGlobalVisibleRect(gridBox);
        for (int i = 0; i < grid.getChildCount(); i++) {
            final View child = grid.getChildAt(i);
            if (!(child instanceof org.telegram.ui.SelectAnimatedEmojiDialog.ImageViewEmoji) || !visible(child)) {
                continue;
            }
            final ReactionsLayoutInBubble.VisibleReaction r = ((org.telegram.ui.SelectAnimatedEmojiDialog.ImageViewEmoji) child).reaction;
            if (r == null) {
                continue;
            }
            final android.graphics.Rect box = new android.graphics.Rect();
            child.getGlobalVisibleRect(box);
            final boolean whole = box.height() >= child.getHeight() - 1 && gridBox.contains(box);
            seen.add((r.sticker ? "s" + r.effectId : r.emojicon) + (whole ? "" : "~"));
            if (!whole) {
                continue;
            }
            if (stickerId != 0 ? r.sticker && r.effectId == stickerId : !r.sticker && PromoDemoMessageEffects.same(r.emojicon, label)) {
                return center(child);
            }
        }
        throw new NotFound(target + ": not fully in view; cells: " + seen);
    }

    static org.telegram.ui.SelectAnimatedEmojiDialog effectPickerDialog() {
        final org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow w = PromoDemoWindows.topOwner(org.telegram.ui.Components.Reactions.CustomEmojiReactionsWindow.class);
        return w != null ? w.getSelectAnimatedEmojiDialog() : null;
    }

    private static PromoDemoAutopilot.Point nav(String element, String label, String target) {
        final BaseFragment fragment = fragment();
        final ActionBar bar = fragment != null ? fragment.getActionBar() : null;
        // Profiles keep the old ActionBar for layout, but show controls in a floating glass header.
        // The Profile tab uses its left control for QR, so it must never receive a scripted Back tap.
        if ("back".equals(element) && fragment instanceof ProfileActivity) {
            if (((ProfileActivity) fragment).hasMainTabs) {
                throw new NotFound(target + ": the profile tab has a QR button instead of Back");
            }
            final SimpleActionBar glass = fragment.getSimpleActionBar();
            if (glass != null && visible(glass) && visible(glass.getBackButton())) {
                return simpleNav(glass, fragment, element, label, target);
            }
        }
        if (bar == null) {
            // a simple-glass screen (LocationActivity, …) has a SimpleActionBar instead: glass pills over the content
            final SimpleActionBar simple = fragment != null ? fragment.getSimpleActionBar() : null;
            if (simple != null) {
                return simpleNav(simple, fragment, element, label, target);
            }
            throw new NotFound(target + ": no action bar (" + screen() + ")");
        }
        switch (element) {
            case "back": {
                final View back = bar.getBackButton();
                if (!visible(back)) {
                    throw new NotFound(target + ": the back button is not visible");
                }
                return center(back);
            }
            case "title": {
                View title = fragment instanceof ChatActivity && ((ChatActivity) fragment).getAvatarContainer() != null
                        ? ((ChatActivity) fragment).getAvatarContainer().getTitleTextView() : bar.getTitleTextView();
                if (!visible(title)) {
                    title = bar.getTitleTextView();
                }
                if (!visible(title)) {
                    throw new NotFound(target + ": no title visible");
                }
                return center(title);
            }
            case "avatar": {
                final View avatar = fragment instanceof ChatActivity && ((ChatActivity) fragment).getAvatarContainer() != null
                        ? ((ChatActivity) fragment).getAvatarContainer().getAvatarImageView() : null;
                if (!visible(avatar)) {
                    throw new NotFound(target + ": no avatar in the action bar of " + screen());
                }
                return center(avatar);
            }
            case "button": {
                View found = findByText(rootsOf(bar), label, true);
                if (found == null && fragment.getFragmentView() != null) {
                    // 13.x: a screen's header buttons (profile, chat) may live in the fragment view, not in the ActionBar
                    found = findByText(rootsOf(fragment.getFragmentView()), label, true);
                }
                if (found == null) {
                    throw new NotFound(target + ": no action bar button '" + label + "' on " + screen() + "; descriptions: " + descriptionsOf(bar, fragment.getFragmentView()));
                }
                return center(clickTarget(found));
            }
        }
        throw new NotFound("unknown nav element in '" + target + "'");
    }

    /** The glass header of a simple-glass screen: nav.back = its back button, nav.button:&lt;label&gt; by text or description. */
    private static PromoDemoAutopilot.Point simpleNav(SimpleActionBar bar, BaseFragment fragment, String element, String label, String target) {
        switch (element) {
            case "back": {
                final View back = bar.getBackButton();
                if (!visible(back)) {
                    throw new NotFound(target + ": the glass header's back button is not visible (" + screen() + ")");
                }
                return center(back);
            }
            case "title": {
                final View title = bar.getTitleTextView();
                if (!visible(title)) {
                    throw new NotFound(target + ": the glass header of " + screen() + " shows no title");
                }
                return center(title);
            }
            case "button": {
                View found = findByText(rootsOf(bar), label, true);
                if (found == null && fragment.getFragmentView() != null) {
                    found = findByText(rootsOf(fragment.getFragmentView()), label, true);
                }
                if (found == null) {
                    throw new NotFound(target + ": no button '" + label + "' in the glass header of " + screen() + "; descriptions: " + descriptionsOf(bar, fragment.getFragmentView()));
                }
                return center(clickTarget(found));
            }
        }
        throw new NotFound(target + ": the glass header of " + screen() + " has no '" + element + "' (back, title, button:<label>)");
    }

    private static PromoDemoAutopilot.Point profile(String element, String label, String part, String target) {
        final ProfileActivity profile = profile();
        if (profile == null) {
            throw new NotFound(target + ": no profile on screen (" + screen() + ")");
        }
        switch (element) {
            case "row":
                if ("businesshours".equalsIgnoreCase(label)) {
                    return hoursRow(profile.getListView(), part, target);
                }
                if ("location".equalsIgnoreCase(label) || "businesslocation".equalsIgnoreCase(label)) {
                    return locationRow(profile.getListView(), part, target);
                }
                return row(profile.getListView(), label, part, target);
            case "tab": {
                final ViewGroup tabs = profile.sharedMediaLayout != null && profile.sharedMediaLayout.scrollSlidingTextTabStrip != null
                        ? profile.sharedMediaLayout.scrollSlidingTextTabStrip.getTabsContainer() : null;
                if (tabs == null || !visible(tabs)) {
                    throw new NotFound(target + ": the profile's tabs are not on screen");
                }
                final View found = findByText(rootsOf(tabs), label, false);
                if (found == null) {
                    throw new NotFound(target + ": no tab '" + label + "'; tabs: " + textsOf(rootsOf(tabs)));
                }
                return center(found);
            }
            case "status": {
                // emoji_status: the status icon (or the premium star) after the own name
                final float[] c = profile.promoDemoNameStatusCenter();
                if (c == null) {
                    throw new NotFound(target + ": no status icon after the name");
                }
                return new PromoDemoAutopilot.Point(c[0], c[1], profile.getFragmentView().getRootView());
            }
            case "statusPill": {
                // last_seen: the "when?" pill after "last seen recently"
                final float[] c = profile.promoDemoStatusPillCenter();
                if (c == null) {
                    throw new NotFound(target + ": no status pill on the profile");
                }
                return new PromoDemoAutopilot.Point(c[0], c[1], profile.getFragmentView().getRootView());
            }
            case "avatar": {
                final View avatar = profile.promoDemoAvatarImage();
                if (!visible(avatar)) {
                    throw new NotFound(target + ": the profile avatar is not visible");
                }
                return center(avatar);
            }
            case "action": {
                final ProfileActionsView actions = profile.promoDemoActionsView();
                final RectF rect = actions != null && visible(actions) ? actions.promoDemoActionRect(label) : null;
                if (rect == null) {
                    throw new NotFound(target + ": no profile action '" + label + "'" + (actions != null ? "; actions: " + actions.promoDemoActionLabels() : " (no actions view)"));
                }
                final int[] loc = new int[2];
                actions.getLocationInWindow(loc);
                return new PromoDemoAutopilot.Point(loc[0] + rect.centerX(), loc[1] + rect.centerY(), actions.getRootView());
            }
        }
        throw new NotFound("unknown profile element in '" + target + "'");
    }

    private static PromoDemoAutopilot.Point settings(String element, String label, String part, String target) {
        final BaseFragment fragment = fragment();
        final View view = fragment != null ? fragment.getFragmentView() : null;
        if (view == null) {
            throw new NotFound(target + ": no screen view (" + screen() + ")");
        }
        if ("slider".equals(element) || "sliderValue".equals(element)) {
            // message_privacy: a SlideIntChooseView's thumb — at its current value, or where it sits at value <label>
            final org.telegram.ui.Cells.SlideIntChooseView slider = slider();
            if (slider == null) {
                throw new NotFound(target + ": no slider on " + screen());
            }
            final Integer value = "sliderValue".equals(element) && label != null ? Integer.valueOf(label.trim()) : null;
            final float[] c = slider.promoDemoThumbCenter(value);
            final int[] loc = new int[2];
            slider.getLocationInWindow(loc);
            return new PromoDemoAutopilot.Point(loc[0] + c[0], loc[1] + c[1], slider.getRootView());
        }
        if (!"row".equals(element)) {
            throw new NotFound("unknown settings element in '" + target + "'");
        }
        final List<View> lists = new ArrayList<>();
        collect(view, lists, v -> v instanceof RecyclerView);
        if (fragment instanceof ProfileActivity && ((ProfileActivity) fragment).getListView() != null) {
            lists.remove(((ProfileActivity) fragment).getListView());
            lists.add(0, ((ProfileActivity) fragment).getListView());
        }
        NotFound last = null;
        for (View list : lists) {
            try {
                return row((RecyclerView) list, label, part, target);
            } catch (NotFound e) {
                last = e;
            }
        }
        throw last != null ? last : new NotFound(target + ": no list on " + screen());
    }

    /** message_privacy: the settings screen's SlideIntChooseView (the price slider), or null. On the UI thread. */
    static org.telegram.ui.Cells.SlideIntChooseView slider() {
        final BaseFragment fragment = fragment();
        final View view = fragment != null ? fragment.getFragmentView() : null;
        if (view == null) {
            return null;
        }
        final List<View> sliders = new ArrayList<>();
        collect(view, sliders, v -> v instanceof org.telegram.ui.Cells.SlideIntChooseView && v.isShown());
        return sliders.isEmpty() ? null : (org.telegram.ui.Cells.SlideIntChooseView) sliders.get(0);
    }

    private static PromoDemoAutopilot.Point sheet(String element, String label, String part, String target) {
        if ("send".equals(element)) {
            // ai_compose: the AI Editor's round send button (an icon, no label to find)
            final org.telegram.ui.Components.AIEditorAlert ai = org.telegram.ui.Components.AIEditorAlert.promoDemoCurrent != null
                    ? org.telegram.ui.Components.AIEditorAlert.promoDemoCurrent.get() : null;
            final View send = ai != null && ai.isShowing() ? ai.promoDemoSendButton() : null;
            if (!visible(send)) {
                throw new NotFound(target + ": no AI Editor send button on screen");
            }
            return center(send);
        }
        if ("asset".equals(element)) {
            // wallpapers: the n-th photo (1-based, reading order) of an attach sheet's gallery grid, in the sheet's window
            final int n = label != null ? Integer.parseInt(label.trim()) : 1;
            final List<View> cells = new ArrayList<>();
            final org.telegram.ui.Components.ChatAttachAlert picker =
                PromoDemoWindows.topOwner(org.telegram.ui.Components.ChatAttachAlert.class);
            if (picker != null && picker.isShowing() && picker.getPhotoLayout() != null) {
                collect(picker.getPhotoLayout().gridView, cells,
                    v -> v instanceof org.telegram.ui.Cells.PhotoAttachPhotoCell && visible(v));
            }
            if (cells.isEmpty()) {
                for (View root : PromoDemoWindows.dialogRoots()) {
                    collect(root, cells, v -> v instanceof org.telegram.ui.Cells.PhotoAttachPhotoCell && visible(v));
                    if (!cells.isEmpty()) {
                        break;
                    }
                }
            }
            cells.sort((a, b) -> {
                final float[] ca = centerInWindow(a), cb = centerInWindow(b);
                return Math.abs(ca[1] - cb[1]) > AndroidUtilities.dp(10) ? Float.compare(ca[1], cb[1]) : Float.compare(ca[0], cb[0]);
            });
            if (n < 1 || n > cells.size()) {
                throw new NotFound(target + ": the gallery shows " + cells.size() + " photos");
            }
            return center(cells.get(n - 1));
        }
        if (!"button".equals(element) && !"row".equals(element)) {
            throw new NotFound("unknown sheet element in '" + target + "'");
        }
        final List<View> dialogs = PromoDemoWindows.dialogRoots();
        View found = "button".equals(element) ? findButtonByText(dialogs, label) : null;
        if (found == null) {
            found = findByText(dialogs, label, "button".equals(element));
        }
        if (found == null) {
            found = findByText(PromoDemoWindows.roots(), label, "button".equals(element)); // a sheet attached inside the activity window
        }
        if (found == null) {
            throw new NotFound(target + ": no '" + label + "' in a sheet; dialogs open: " + dialogs.size() + "; texts: " + textsOf(dialogs));
        }
        final View click = clickTarget(found);
        if ("value".equals(part)) {
            return center(found);
        }
        if ("chevron".equals(part)) {
            final float[] c = centerInWindow(click);
            return new PromoDemoAutopilot.Point(c[0] + click.getWidth() / 2f - AndroidUtilities.dp(22), c[1], click.getRootView());
        }
        return center(click);
    }

    /**
     * animated_emoji: the composer's emoji panel — {@code emoji.tile:<shortName>:<n | alt>} (a visible grid tile of an
     * installed pack's item) and {@code emoji.tab:<shortName>} (the pack's tab in the strip).
     */
    private static PromoDemoAutopilot.Point emoji(String element, String label, String target) {
        final ChatActivity chat = chat();
        final org.telegram.ui.Components.ChatActivityEnterView enter = chat != null ? chat.getChatActivityEnterView() : null;
        final org.telegram.ui.Components.EmojiView ev = enter != null ? enter.getEmojiView() : null;
        if (ev == null || !visible(ev)) {
            throw new NotFound(target + ": no emoji panel on screen");
        }
        if ("tab".equals(element)) {
            final View tab = ev.promoDemoPackTab(label);
            if (!visible(tab)) {
                throw new NotFound(target + ": no visible tab for pack '" + label + "'");
            }
            return center(tab);
        }
        if ("tile".equals(element) && label != null && label.contains(":")) {
            final String shortName = label.substring(0, label.indexOf(':'));
            final String key = label.substring(label.indexOf(':') + 1);
            final TLRPC.Document doc = PromoDemoEmoji.packDocument(shortName, key);
            if (doc == null) {
                throw new NotFound(target + ": pack '" + shortName + "' has no item '" + key + "'");
            }
            final RecyclerView grid = ev.promoDemoEmojiGrid();
            for (int i = 0; grid != null && i < grid.getChildCount(); i++) {
                final View child = grid.getChildAt(i);
                if (org.telegram.ui.Components.EmojiView.promoDemoTileDocumentId(child) == doc.id && visible(child)) {
                    return center(child);
                }
            }
            throw new NotFound(target + ": the item is not on screen in the emoji grid");
        }
        throw new NotFound("unknown emoji element in '" + target + "' (tile:<pack>:<n|alt>, tab:<pack>)");
    }

    private static PromoDemoAutopilot.Point alert(String element, String label, String target) {
        if (!"button".equals(element)) {
            throw new NotFound("unknown alert element in '" + target + "'");
        }
        final List<View> dialogs = PromoDemoWindows.dialogRoots();
        View found = findByText(dialogs, label, true);
        if (found == null) {
            found = findByText(PromoDemoWindows.roots(), label, true);
        }
        if (found == null) {
            throw new NotFound(target + ": no alert button '" + label + "'; dialogs open: " + dialogs.size() + "; texts: " + textsOf(dialogs));
        }
        // stage 2 (DECISIONS 50): the label's own centre — its first clickable ancestor can be a container spanning other
        // rows (message_privacy: the Pay ring landed on the "Don't ask me again" row, 50 dp above the button); a touch or
        // a click at the label's centre still reaches the button
        return center(found);
    }

    /**
     * The business-hours row of a profile (profile.row:BusinessHours, a ProfileHoursCell, found by its class so the
     * name is language-neutral): .chevron = the centre of its expand/collapse arrow (the same point collapsed and
     * expanded: the arrow sits in the status line, which does not move), .value = the status line's right text,
     * else the row's centre.
     */
    private static PromoDemoAutopilot.Point hoursRow(RecyclerView list, String part, String target) {
        if (list == null || !visible(list)) {
            throw new NotFound(target + ": the list is not on screen");
        }
        for (int i = 0; i < list.getChildCount(); i++) {
            final View cell = list.getChildAt(i);
            if (!(cell instanceof ProfileHoursCell) || !visible(cell)) {
                continue;
            }
            if ("chevron".equals(part)) {
                final View arrow = ((ProfileHoursCell) cell).promoDemoArrowView();
                if (!visible(arrow)) {
                    throw new NotFound(target + ": the hours row has no visible arrow (24/7 hours show none)");
                }
                // the arrow is drawn scaled (0.6) and rotates 180° when the row expands: getLocationInWindow would
                // report its transformed origin, so the centre comes from its layout inside the (untransformed) parent
                final View parent = (View) arrow.getParent();
                final int[] loc = new int[2];
                parent.getLocationInWindow(loc);
                return new PromoDemoAutopilot.Point(loc[0] + arrow.getLeft() + arrow.getWidth() / 2f, loc[1] + arrow.getTop() + arrow.getHeight() / 2f, cell.getRootView());
            }
            if ("value".equals(part)) {
                final float[] c = centerInWindow(cell);
                return new PromoDemoAutopilot.Point(c[0] + cell.getWidth() / 2f - AndroidUtilities.dp(80), c[1], cell.getRootView());
            }
            return center(cell);
        }
        throw new NotFound(target + ": no business-hours row on screen (seed the contact's businessHours)");
    }

    /**
     * The business-location row of a profile (profile.row:Location or BusinessLocation, a ProfileLocationCell found by
     * its class, so the name is language-neutral): .thumbnail = the centre of its 44 dp map thumbnail, .value = the
     * address text, else the row's centre (the whole row opens the map).
     */
    private static PromoDemoAutopilot.Point locationRow(RecyclerView list, String part, String target) {
        if (list == null || !visible(list)) {
            throw new NotFound(target + ": the list is not on screen");
        }
        for (int i = 0; i < list.getChildCount(); i++) {
            final View cell = list.getChildAt(i);
            if (!(cell instanceof ProfileLocationCell) || !visible(cell)) {
                continue;
            }
            if ("thumbnail".equals(part)) {
                final float[] c = ((ProfileLocationCell) cell).promoDemoThumbCenter();
                final int[] loc = new int[2];
                cell.getLocationInWindow(loc);
                return new PromoDemoAutopilot.Point(loc[0] + c[0], loc[1] + c[1], cell.getRootView());
            }
            if ("value".equals(part)) {
                return center(((ProfileLocationCell) cell).promoDemoAddressView());
            }
            return center(cell);
        }
        throw new NotFound(target + ": no business-location row on screen (seed the contact's businessLocation)");
    }

    /** A list row by its text (any text-bearing view inside the row), with the .value / .chevron parts. */
    private static PromoDemoAutopilot.Point row(RecyclerView list, String label, String part, String target) {
        if (list == null || !visible(list)) {
            throw new NotFound(target + ": the list is not on screen");
        }
        final ArrayList<String> seen = new ArrayList<>();
        for (int i = 0; i < list.getChildCount(); i++) {
            final View cell = list.getChildAt(i);
            if (!visible(cell)) {
                continue;
            }
            final List<View> texts = new ArrayList<>();
            collect(cell, texts, v -> !TextUtils.isEmpty(textOf(v)));
            if (!TextUtils.isEmpty(textOf(cell)) && !texts.contains(cell)) {
                texts.add(0, cell);
            }
            View hit = null;
            for (View t : texts) {
                final String text = textOf(t);
                seen.add(text);
                if (same(text, label)) {
                    hit = t;
                    break;
                }
            }
            if (hit == null) {
                continue;
            }
            if ("value".equals(part)) {
                View value = null;
                if (cell instanceof TextCell) {
                    value = ((TextCell) cell).getValueTextView();
                } else if (cell instanceof TextSettingsCell) {
                    value = ((TextSettingsCell) cell).getValueTextView();
                } else if (cell instanceof TextDetailCell) {
                    value = ((TextDetailCell) cell).textView == hit ? ((TextDetailCell) cell).valueTextView : ((TextDetailCell) cell).textView;
                }
                if (value == null) {
                    for (View t : texts) {
                        if (t != hit && t != cell) {
                            value = t;
                            break;
                        }
                    }
                }
                if (!visible(value)) {
                    throw new NotFound(target + ": the row has no visible value part");
                }
                return center(value);
            }
            if ("chevron".equals(part)) {
                final float[] c = centerInWindow(cell);
                return new PromoDemoAutopilot.Point(c[0] + cell.getWidth() / 2f - AndroidUtilities.dp(22), c[1], cell.getRootView());
            }
            return center(cell);
        }
        throw new NotFound(target + ": no row '" + label + "' on screen; rows: " + seen);
    }

    // ---------------------------------------------------------------- screens

    static BaseFragment fragment() {
        return LaunchActivity.getLastFragmentIncludeMainTabs();
    }

    static ChatActivity chat() {
        final BaseFragment f = fragment();
        return f instanceof ChatActivity ? (ChatActivity) f : null;
    }

    static DialogsActivity dialogs() {
        final BaseFragment f = fragment();
        if (f instanceof DialogsActivity) {
            return (DialogsActivity) f;
        }
        final BaseFragment last = LaunchActivity.getLastFragment();
        if (last instanceof MainTabsActivity) {
            return ((MainTabsActivity) last).getDialogsActivity();
        }
        return null;
    }

    static ProfileActivity profile() {
        final BaseFragment f = fragment();
        return f instanceof ProfileActivity ? (ProfileActivity) f : null;
    }

    static String screen() {
        final BaseFragment f = fragment();
        return f == null ? "no fragment" : f.getClass().getSimpleName();
    }

    /** The n-th newest message (0 = newest) or the newest whose text starts with the label; service rows are skipped. */
    static MessageObject message(ChatActivity chat, int index, String prefix, String target) {
        final ArrayList<MessageObject> ordered = new ArrayList<>();
        for (MessageObject m : chat.messages) {
            if (m == null || m.isDateObject || m.type == MessageObject.TYPE_DATE || m.messageOwner == null
                    || m.messageOwner instanceof TLRPC.TL_messageService || m.messageOwner.action != null) {
                continue;
            }
            ordered.add(m);
        }
        if (prefix != null) {
            final String want = norm(prefix);
            for (MessageObject m : ordered) {
                if (norm(m.messageText).startsWith(want)) {
                    return m;
                }
            }
            final ArrayList<String> seen = new ArrayList<>();
            for (MessageObject m : ordered) {
                seen.add(brief(m));
            }
            throw new NotFound(target + ": no message starting with '" + prefix + "'; messages: " + seen);
        }
        final int n = Math.max(0, index);
        if (n >= ordered.size()) {
            throw new NotFound(target + ": the chat has only " + ordered.size() + " messages");
        }
        return ordered.get(n);
    }

    static ChatMessageCell cellOf(ChatActivity chat, MessageObject object) {
        final RecyclerListView list = chat.getChatListView();
        if (list == null || object == null) {
            return null;
        }
        for (int i = 0; i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof ChatMessageCell && visible(child)) {
                final MessageObject m = ((ChatMessageCell) child).getMessageObject();
                if (m != null && m.getId() == object.getId() && m.getDialogId() == object.getDialogId()) {
                    return (ChatMessageCell) child;
                }
            }
        }
        return null;
    }

    static String brief(MessageObject m) {
        final String t = m.messageText == null ? "" : m.messageText.toString().replace('\n', ' ');
        return t.length() > 24 ? t.substring(0, 24) + "…" : t;
    }

    static String reactionKey(ReactionsLayoutInBubble.VisibleReaction r) {
        if (r == null) {
            return "";
        }
        if (!TextUtils.isEmpty(r.emojicon)) {
            return r.emojicon;
        }
        return String.valueOf(r.documentId);
    }

    /** saved_tags: a custom-emoji reaction's emoji (its document's alt), or null. */
    static String reactionAlt(ReactionsLayoutInBubble.VisibleReaction r) {
        if (r == null || r.documentId == 0) {
            return null;
        }
        final TLRPC.Document d = org.telegram.ui.Components.AnimatedEmojiDrawable.findDocument(org.telegram.messenger.UserConfig.selectedAccount, r.documentId);
        return d != null ? MessageObject.findAnimatedEmojiEmoticon(d, null) : null;
    }

    /** saved_tags: the chat's tag chip strip (search mode): searchTags.item:&lt;emoji or title&gt;. */
    private static PromoDemoAutopilot.Point searchTags(String element, String label, String target) {
        final ChatActivity chat = chat();
        final org.telegram.ui.Components.SearchTagsList list = chat != null ? chat.actionBarSearchTags : null;
        if (list == null || !list.isShown()) {
            throw new NotFound(target + ": no tag strip on screen (" + screen() + ")");
        }
        if (!"item".equals(element)) {
            throw new NotFound("unknown searchTags element in '" + target + "'");
        }
        final View chip = list.promoDemoChip(label);
        if (chip == null || !visible(chip)) {
            throw new NotFound(target + ": no visible chip '" + label + "'; chips: " + list.promoDemoLabels());
        }
        return center(chip);
    }

    static String reactionKey(TLRPC.Reaction r) {
        if (r instanceof TLRPC.TL_reactionEmoji) {
            return ((TLRPC.TL_reactionEmoji) r).emoticon;
        }
        if (r instanceof TLRPC.TL_reactionCustomEmoji) {
            return String.valueOf(((TLRPC.TL_reactionCustomEmoji) r).document_id);
        }
        return r == null ? "" : r.getClass().getSimpleName();
    }

    static String dialogTitle(DialogCell cell) {
        final long did = cell.getDialogId();
        if (cell.isFolderCell()) {
            return LocaleController.getString(R.string.ArchivedChats);
        }
        final MessagesController mc = MessagesController.getInstance(org.telegram.messenger.UserConfig.selectedAccount);
        if (DialogObject.isUserDialog(did)) {
            final TLRPC.User user = mc.getUser(did);
            if (user != null && user.self) {
                return LocaleController.getString(R.string.SavedMessages);
            }
            return user != null ? UserObject.getUserName(user) : String.valueOf(did);
        }
        final TLRPC.Chat chat = mc.getChat(-did);
        return chat != null ? chat.title : String.valueOf(did);
    }

    // ---------------------------------------------------------------- text search

    /** "@Key" is an Android string key, resolved through the app's localization; anything else is literal. */
    static String label(String raw) {
        if (raw != null && raw.startsWith("@") && raw.length() > 1) {
            final String s = LocaleController.getString(raw.substring(1));
            if (s == null || s.startsWith("LOC_ERR")) {
                throw new NotFound("unknown string key '" + raw + "'");
            }
            return s;
        }
        return raw;
    }

    static String norm(CharSequence s) {
        if (s == null) {
            return "";
        }
        return s.toString().replace(' ', ' ').replace("…", "...").trim().replaceAll("\\s+", " ").toLowerCase(Locale.ROOT);
    }

    static boolean same(CharSequence text, String wanted) {
        if (wanted == null) {
            return false;
        }
        // a ColoredImageSpan's "^" placeholder before a button's label (gifts: "^  Upgrade for Free") is not text
        final String a = norm(text).replaceFirst("^\\^\\s+", ""), b = norm(wanted);
        return !a.isEmpty() && (a.equals(b) || a.equals(b + "...") || a.equals(b + ":"));
    }

    /** The visible text of a view: a TextView's text, or whatever a getText() method returns (SimpleTextView, AnimatedTextView, cells). */
    static String textOf(View v) {
        if (v == null) {
            return null;
        }
        if (v instanceof TextView) {
            final CharSequence t = ((TextView) v).getText();
            return t == null ? null : t.toString();
        }
        if (v instanceof org.telegram.ui.Stories.recorder.ButtonWithCounterView) {
            final CharSequence t = ((org.telegram.ui.Stories.recorder.ButtonWithCounterView) v).text.getText();
            return t == null ? null : t.toString();
        }
        if (v instanceof ViewGroup && !(v instanceof TextCell)) {
            return null; // containers: their children are visited
        }
        try {
            final Method m = v.getClass().getMethod("getText");
            final Object t = m.invoke(v);
            return t == null ? null : t.toString();
        } catch (Throwable ignore) {
            return null;
        }
    }

    private static String descriptionOf(View v) {
        final CharSequence d = v != null ? v.getContentDescription() : null;
        return d == null ? null : d.toString();
    }

    interface Pred {
        boolean test(View v);
    }

    static void collect(View v, List<View> out, Pred p) {
        if (!visible(v)) {
            return;
        }
        if (p.test(v)) {
            out.add(v);
        }
        if (v instanceof ViewGroup) {
            final ViewGroup g = (ViewGroup) v;
            for (int i = 0; i < g.getChildCount(); i++) {
                collect(g.getChildAt(i), out, p);
            }
        }
    }

    /** The first visible view in the roots (in order) whose text equals the label; with descriptions, a content description counts too. */
    /** pm_noforwards: of the views showing {@code label}, the last one inside something clickable (a sheet's title can read like its button). */
    static View findButtonByText(List<View> roots, String label) {
        if (label == null) {
            return null;
        }
        View best = null;
        for (View root : roots) {
            final List<View> hits = new ArrayList<>();
            collect(root, hits, v -> same(textOf(v), label) || same(descriptionOf(v), label));
            for (View v : hits) {
                final View c = clickTarget(v);
                if (c != null && (c.isClickable() || c.hasOnClickListeners())) {
                    best = v;
                }
            }
        }
        return best;
    }

    static View findByText(List<View> roots, String label, boolean descriptions) {
        if (label == null) {
            return null;
        }
        for (View root : roots) {
            final List<View> hits = new ArrayList<>();
            collect(root, hits, v -> same(textOf(v), label) || descriptions && same(descriptionOf(v), label));
            if (!hits.isEmpty()) {
                return hits.get(0);
            }
        }
        return null;
    }

    static List<String> descriptionsOf(View... roots) {
        final ArrayList<String> out = new ArrayList<>();
        for (View root : roots) {
            if (root == null) {
                continue;
            }
            final List<View> hits = new ArrayList<>();
            collect(root, hits, v -> !TextUtils.isEmpty(descriptionOf(v)));
            for (View v : hits) {
                final String t = descriptionOf(v).replace('\n', ' ');
                out.add(t.length() > 30 ? t.substring(0, 30) + "…" : t);
                if (out.size() >= 40) {
                    return out;
                }
            }
        }
        return out;
    }

    static List<String> textsOf(List<View> roots) {
        final ArrayList<String> out = new ArrayList<>();
        for (View root : roots) {
            final List<View> hits = new ArrayList<>();
            collect(root, hits, v -> !TextUtils.isEmpty(textOf(v)));
            for (View v : hits) {
                final String t = textOf(v).replace('\n', ' ');
                out.add(t.length() > 30 ? t.substring(0, 30) + "…" : t);
                if (out.size() >= 40) {
                    return out;
                }
            }
        }
        return out;
    }

    static List<View> rootsOf(View v) {
        final ArrayList<View> out = new ArrayList<>();
        if (v != null) {
            out.add(v);
        }
        return out;
    }

    /** The view that takes the tap for a matched text: the nearest clickable ancestor, or the list row that holds it. */
    static View clickTarget(View v) {
        View p = v;
        while (p != null) {
            if (p.isClickable() || p.hasOnClickListeners()) {
                return p;
            }
            final ViewParent parent = p.getParent();
            if (parent instanceof RecyclerView) {
                return p;
            }
            if (!(parent instanceof View)) {
                break;
            }
            p = (View) parent;
        }
        return v;
    }

    static boolean visible(View v) {
        return v != null && v.isShown() && v.getWidth() > 0 && v.getHeight() > 0 && v.getAlpha() > 0.05f;
    }

    static float[] centerInWindow(View v) {
        final int[] loc = new int[2];
        v.getLocationInWindow(loc);
        return new float[]{loc[0] + v.getWidth() / 2f, loc[1] + v.getHeight() / 2f};
    }

    static PromoDemoAutopilot.Point center(View v) {
        final float[] c = centerInWindow(v);
        return new PromoDemoAutopilot.Point(c[0], c[1], v.getRootView());
    }

    /**
     * quick_replies: the chat's "/" panel — row:/name (the quick reply row of that shortcut), list (the middle of the
     * panel's visible rows: a touch above the panel's top passes through to the chat).
     */
    private static PromoDemoAutopilot.Point mentions(String element, String label, String target) {
        final ChatActivity chat = chat();
        final org.telegram.ui.Components.MentionsContainerView panel = chat != null ? chat.promoDemoMentionContainer() : null;
        if (panel == null || panel.getVisibility() != View.VISIBLE) {
            throw new NotFound(target + ": no \"/\" panel on screen");
        }
        final RecyclerView list = panel.getListView();
        final View decor = list.getRootView();
        final int[] dl = new int[2];
        decor.getLocationOnScreen(dl);
        final int screenTop = 0, screenBottom = decor.getHeight();
        View best = null;
        int top = Integer.MAX_VALUE, bottom = Integer.MIN_VALUE;
        for (int i = 0; i < list.getChildCount(); i++) {
            final View c = list.getChildAt(i);
            if (!(c instanceof org.telegram.ui.Business.QuickRepliesActivity.QuickReplyView)) {
                continue;
            }
            final int[] loc = new int[2];
            c.getLocationInWindow(loc);
            final int[] pl = new int[2];
            panel.getLocationInWindow(pl);
            final float panelTop = pl[1] + panel.promoDemoVisibleTop();
            if (loc[1] + c.getHeight() / 2f < panelTop || loc[1] > screenBottom) {
                continue; // below the panel's visible top only
            }
            top = Math.min(top, loc[1]);
            bottom = Math.max(bottom, loc[1] + c.getHeight());
            if ("row".equals(element) && label != null) {
                final String name = ((org.telegram.ui.Business.QuickRepliesActivity.QuickReplyView) c).promoDemoName;
                if (name != null && ("/" + name).equalsIgnoreCase(label.startsWith("/") ? label : "/" + label)) {
                    best = c;
                }
            }
        }
        if ("row".equals(element)) {
            if (best == null) {
                throw new NotFound(target + ": no visible quick reply row " + label);
            }
            return center(best);
        }
        if ("list".equals(element)) {
            if (top == Integer.MAX_VALUE) {
                throw new NotFound(target + ": the panel shows no rows");
            }
            return new PromoDemoAutopilot.Point(decor.getWidth() / 2f, (top + bottom) / 2f, decor);
        }
        throw new NotFound("unknown mentions element in '" + target + "' (row:/name, list)");
    }

    /** business_bots: the Chatbots screen — field (the bot search field), add (the first found bot's "Add"). */
    private static PromoDemoAutopilot.Point chatbots(String element, String target) {
        final BaseFragment f = fragment();
        if (!(f instanceof org.telegram.ui.Business.ChatbotsActivity)) {
            throw new NotFound(target + ": the Chatbots screen is not open (" + screen() + ")");
        }
        final org.telegram.ui.Business.ChatbotsActivity bots = (org.telegram.ui.Business.ChatbotsActivity) f;
        switch (element) {
            case "field": {
                final View v = bots.promoDemoEditText();
                if (!visible(v)) {
                    throw new NotFound(target + ": the bot field is not visible");
                }
                return center(v);
            }
            case "add": {
                final List<View> cells = new ArrayList<>();
                collect(bots.promoDemoListView(), cells, v -> v instanceof org.telegram.ui.Cells.UserCell && ((org.telegram.ui.Cells.UserCell) v).promoDemoAddButton() != null);
                for (View c : cells) {
                    final View add = ((org.telegram.ui.Cells.UserCell) c).promoDemoAddButton();
                    if (visible(add)) {
                        return center(add);
                    }
                }
                throw new NotFound(target + ": no found bot with an Add button");
            }
        }
        throw new NotFound("unknown chatbots element in '" + target + "'");
    }

    // ---------------------------------------------------------------- lists (scroll beats)

    /** The list a "scroll" beat names: chatList, chat, profile, settings, sheet, reactions. */
    static RecyclerView list(String name) {
        switch (name == null ? "" : name) {
            case "top": {
                // gifts: the top screen's tallest visible list (the appearance screen, the resale store)
                final BaseFragment f = org.telegram.ui.LaunchActivity.getLastFragment();
                final View root = f != null ? f.getFragmentView() : null;
                RecyclerView best = null;
                if (root != null) {
                    final List<View> found = new ArrayList<>();
                    collect(root, found, v -> v instanceof RecyclerView && visible(v) && v.canScrollVertically(1));
                    for (View v : found) {
                        if (best == null || (long) v.getHeight() * v.getWidth() > (long) best.getHeight() * best.getWidth()) {
                            best = (RecyclerView) v;
                        }
                    }
                }
                if (best == null) {
                    throw new NotFound("scroll top: no list on the top screen (" + screen() + ")");
                }
                return best;
            }
            case "editor.document": {
                final RecyclerView l = PromoDemoRichEditor.document();
                if (l == null) {
                    throw new NotFound("scroll editor.document: no article editor on screen (" + screen() + ")");
                }
                return l;
            }
            case "chatList": {
                final DialogsActivity d = dialogs();
                final RecyclerView l = d != null ? d.promoDemoListView() : null;
                if (l == null) {
                    throw new NotFound("scroll chatList: the chat list is not on screen (" + screen() + ")");
                }
                return l;
            }
            case "chat": {
                final ChatActivity c = chat();
                if (c == null || c.getChatListView() == null) {
                    throw new NotFound("scroll chat: no chat on screen (" + screen() + ")");
                }
                return c.getChatListView();
            }
            case "profile":
            case "settings": {
                final BaseFragment f = fragment();
                if (f instanceof ProfileActivity && ((ProfileActivity) f).getListView() != null) {
                    return ((ProfileActivity) f).getListView();
                }
                final View view = f != null ? f.getFragmentView() : null;
                final List<View> lists = new ArrayList<>();
                if (view != null) {
                    collect(view, lists, v -> v instanceof RecyclerView);
                }
                if (lists.isEmpty()) {
                    throw new NotFound("scroll " + name + ": no list on " + screen());
                }
                return (RecyclerView) lists.get(0);
            }
            case "emoji": {
                // animated_emoji: the composer's emoji grid
                final ChatActivity chat = chat();
                final org.telegram.ui.Components.EmojiView ev = chat != null && chat.getChatActivityEnterView() != null ? chat.getChatActivityEnterView().getEmojiView() : null;
                if (ev == null || ev.promoDemoEmojiGrid() == null) {
                    throw new NotFound("scroll emoji: no emoji panel on screen");
                }
                return ev.promoDemoEmojiGrid();
            }
            case "sheet": {
                for (View root : PromoDemoWindows.dialogRoots()) {
                    final List<View> lists = new ArrayList<>();
                    collect(root, lists, v -> v instanceof RecyclerView);
                    if (!lists.isEmpty()) {
                        return (RecyclerView) lists.get(0);
                    }
                }
                throw new NotFound("scroll sheet: no sheet with a list on screen");
            }
            case "effectPicker": {
                // effects: the expanded effect picker's grid
                final org.telegram.ui.SelectAnimatedEmojiDialog d = effectPickerDialog();
                if (d == null || d.emojiGridView == null) {
                    throw new NotFound("scroll effectPicker: no effect picker on screen");
                }
                return d.emojiGridView;
            }
            case "reactions": {
                for (View root : PromoDemoWindows.roots()) {
                    final List<View> found = new ArrayList<>();
                    collect(root, found, v -> v instanceof ReactionsContainerLayout);
                    if (!found.isEmpty()) {
                        return ((ReactionsContainerLayout) found.get(0)).recyclerListView;
                    }
                }
                throw new NotFound("scroll reactions: no reactions bar on screen");
            }
        }
        throw new NotFound("scroll: unknown list '" + name + "' (chatList, chat, profile, settings, sheet, reactions)");
    }
}

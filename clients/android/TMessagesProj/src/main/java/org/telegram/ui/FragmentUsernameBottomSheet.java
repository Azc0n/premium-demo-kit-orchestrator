package org.telegram.ui;

import static org.telegram.messenger.AndroidUtilities.dp;
import static org.telegram.messenger.LocaleController.getString;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffColorFilter;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;
import android.text.SpannableString;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.annotation.NonNull;

import org.telegram.PhoneFormat.PhoneFormat;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.BillingController;
import org.telegram.messenger.Emoji;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.UserObject;
import org.telegram.messenger.browser.Browser;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_fragment;
import org.telegram.ui.ActionBar.BottomSheet;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.ActionBar.ThemeBind;
import org.telegram.ui.Components.AvatarDrawable;
import org.telegram.ui.Components.BackupImageView;
import org.telegram.ui.Components.BulletinFactory;
import org.telegram.ui.Components.ColoredImageSpan;
import org.telegram.ui.Components.ForegroundColorSpanThemable;
import org.telegram.ui.Components.ItemOptions;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.LinkSpanDrawable;
import org.telegram.ui.Components.RLottieImageView;
import org.telegram.ui.Components.TableView;
import org.telegram.ui.QrShare.Backdrops;
import org.telegram.ui.Stories.recorder.ButtonWithCounterView;
import org.telegram.ui.Wallet.WalletStakingUI;

import java.util.Locale;

public class FragmentUsernameBottomSheet {

    public static final int TYPE_USERNAME = 0;
    public static final int TYPE_PHONE = 1;

    public static void open(
        Context context,
        int type,
        String name,
        TLObject owner,
        TL_fragment.TL_collectibleInfo info,
        Theme.ResourcesProvider resourcesProvider
    ) {
        if (type == TYPE_USERNAME) {
            openUsername(context, name, info, resourcesProvider);
            return;
        }
        BottomSheet sheet = new BottomSheet(context, false, resourcesProvider);
        sheet.fixNavigationBarKey(Theme.key_dialogBackground);

        LinearLayout layout = new LinearLayout(context);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(dp(16), 0, dp(16), 0);

        FrameLayout imageContainerView = new FrameLayout(context);
        ThemeBind.fillBackground(imageContainerView, Theme.createCircleDrawable(dp(80), Theme.getColor(Theme.key_featuredStickers_addButton, resourcesProvider)), ThemeBind.of(Theme.key_featuredStickers_addButton), resourcesProvider);
        layout.addView(imageContainerView, LayoutHelper.createLinear(80, 80, Gravity.CENTER_HORIZONTAL, 0, 16, 0, 16));

        RLottieImageView imageView = new RLottieImageView(context);
        imageView.setScaleType(ImageView.ScaleType.CENTER);
        int sz = type == TYPE_USERNAME ? 70 : 78;
        imageView.setAnimation(type == TYPE_USERNAME ? R.raw.fragment_username : R.raw.fragment, sz, sz);
        imageView.playAnimation();
        imageView.setColorFilter(new PorterDuffColorFilter(Color.WHITE, PorterDuff.Mode.SRC_IN));
        if (type == TYPE_USERNAME) {
            imageView.setScaleX(0.86f);
            imageView.setScaleY(0.86f);
        } else {
            imageView.setTranslationY(dp(2));
        }
        imageContainerView.addView(imageView, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.MATCH_PARENT, Gravity.CENTER));

        final String ownerName;
        if (owner instanceof TLRPC.User) {
            ownerName = UserObject.getUserName((TLRPC.User) owner);
        } else if (owner instanceof TLRPC.Chat) {
            ownerName = ((TLRPC.Chat) owner).title;
        } else {
            ownerName = "";
        }

        final String money = BillingController.getInstance().formatCurrency(info.amount, info.currency);
        final String crypto_money = BillingController.getInstance().formatCurrency(info.crypto_amount, info.crypto_currency);

        String title;
        String message;
        String link;
        if (type == TYPE_USERNAME) {
            title = LocaleController.formatString(R.string.FragmentUsernameTitle, "@" + name);
            message = LocaleController.formatString(R.string.FragmentUsernameMessage, LocaleController.formatShortDateTime(info.purchase_date), crypto_money, TextUtils.isEmpty(money) ? "" : "(" + money + ")");
            link = MessagesController.getInstance(UserConfig.selectedAccount).linkPrefix + "/" + name;
        } else if (type == TYPE_PHONE) {
            title = LocaleController.formatString(R.string.FragmentPhoneTitle, PhoneFormat.getInstance().format("+" + name));
            message = LocaleController.formatString(R.string.FragmentPhoneMessage, LocaleController.formatShortDateTime(info.purchase_date), crypto_money, TextUtils.isEmpty(money) ? "" : "(" + money + ")");
            link = PhoneFormat.getInstance().format("+" + name);
        } else {
            return;
        }

        Runnable copy = link != null ? () -> {
            AndroidUtilities.addToClipboard(link);
            if (type == TYPE_PHONE) {
                BulletinFactory.of(sheet.getContainer(), resourcesProvider).createCopyBulletin(getString(R.string.PhoneCopied)).show();
            } else {
                BulletinFactory.of(sheet.getContainer(), resourcesProvider).createCopyLinkBulletin().show();
            }
        } : null;

        CharSequence titleSpanned = AndroidUtilities.replaceSingleTag(title, copy);

        final SpannableString tonIcon = new SpannableString("TON");
        ColoredImageSpan span = new ColoredImageSpan(R.drawable.mini_gram_16);
        span.recolorDrawable = false;
        span.setWidth(dp(13));
        tonIcon.setSpan(span, 0, tonIcon.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        CharSequence messageSpanned = AndroidUtilities.replaceCharSequence("TON", AndroidUtilities.replaceTags(message), tonIcon);

        TextView headerView = new LinkSpanDrawable.LinksTextView(context);
        headerView.setTypeface(AndroidUtilities.bold());
        headerView.setGravity(Gravity.CENTER);
        ThemeBind.textColor(headerView, Theme.key_dialogTextBlack, resourcesProvider);
        ThemeBind.linkTextColor(headerView, Theme.key_windowBackgroundWhiteBlueText2, resourcesProvider);
        headerView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 16);
        headerView.setText(titleSpanned);
        layout.addView(headerView, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.CENTER_HORIZONTAL, 42, 0, 42, 0));

        FrameLayout chipLayout = new FrameLayout(context);
        ThemeBind.fillBackground(chipLayout, Theme.createRoundRectDrawable(dp(28), dp(28), Theme.getColor(Theme.key_groupcreate_spanBackground, resourcesProvider)), ThemeBind.of(Theme.key_groupcreate_spanBackground), resourcesProvider);

        BackupImageView chipAvatar = new BackupImageView(context);
        chipAvatar.setRoundRadius(dp(28));
        AvatarDrawable avatarDrawable = new AvatarDrawable();
        avatarDrawable.setInfo(owner);
        chipAvatar.setForUserOrChat(owner, avatarDrawable);
        chipLayout.addView(chipAvatar, LayoutHelper.createFrame(28, 28, Gravity.LEFT | Gravity.TOP));

        TextView chipText = new TextView(context);
        ThemeBind.textColor(chipText, Theme.key_dialogTextBlack, resourcesProvider);
        chipText.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 13);
        chipText.setSingleLine();
        chipText.setText(Emoji.replaceEmoji(ownerName, chipText.getPaint().getFontMetricsInt(), false));
        chipLayout.addView(chipText, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.CENTER_VERTICAL | Gravity.LEFT, 37, 0, 10, 0));

        layout.addView(chipLayout, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, 28, Gravity.CENTER_HORIZONTAL, 42, 10, 42, 18));

        TextView descriptionView = new TextView(context);
        descriptionView.setGravity(Gravity.CENTER);
        ThemeBind.textColor(descriptionView, Theme.key_dialogTextBlack, resourcesProvider);
        descriptionView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 14);
        descriptionView.setText(messageSpanned);
        layout.addView(descriptionView, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.CENTER_HORIZONTAL, 32, 0, 32, 19));

        ButtonWithCounterView button = new ButtonWithCounterView(context, resourcesProvider).setRound();
        button.setText(getString(R.string.FragmentUsernameOpen), false);
        button.setOnClickListener(v -> {
            Browser.openUrl(context, info.url);
        });
        layout.addView(button, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 48, 6, 0, 6, 0));

        if (copy != null) {
            ButtonWithCounterView button2 = new ButtonWithCounterView(context, resourcesProvider).setRound().setNeutral();
            button2.setText(getString(type == TYPE_USERNAME ? R.string.FragmentUsernameCopy : R.string.FragmentPhoneCopy), false);
            button2.setOnClickListener(v -> {
                copy.run();
                sheet.dismiss();
            });
            layout.addView(button2, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 48, 6, 6, 6, 0));
        }

        sheet.setCustomView(layout);
        sheet.show();
    }

    /** A collectible username: its card on a backdrop, when and for how much it was bought, and its link. */
    private static void openUsername(Context context, String username, TL_fragment.TL_collectibleInfo info, Theme.ResourcesProvider resourcesProvider) {
        final BottomSheet sheet = new BottomSheet(context, false, resourcesProvider);
        sheet.fixNavigationBarKey(Theme.key_dialogBackground);
        // the backdrop reaches the sheet's rounded top
        sheet.setApplyTopPadding(false);

        final LinearLayout layout = new LinearLayout(context);
        layout.setOrientation(LinearLayout.VERTICAL);

        final String link = MessagesController.getInstance(UserConfig.selectedAccount).linkPrefix + "/" + username;
        final UsernameHeaderView header = new UsernameHeaderView(context, username);
        layout.addView(header, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, UsernameHeaderView.HEIGHT_DP));

        final ImageView menu = new ImageView(context);
        menu.setScaleType(ImageView.ScaleType.CENTER);
        menu.setImageResource(R.drawable.ic_ab_other);
        menu.setColorFilter(new PorterDuffColorFilter(Color.WHITE, PorterDuff.Mode.SRC_IN));
        menu.setBackground(Theme.createSelectorDrawable(0x20FFFFFF, Theme.RIPPLE_MASK_CIRCLE_20DP));
        menu.setContentDescription(getString(R.string.AccDescrMoreOptions));
        // the sheet is low on the screen: without "down" the menu would grow up out of the button, over the sheet's top
        menu.setOnClickListener(v -> sheet.showSimpleMenu(menu, ItemOptions.makeOptions(sheet.getContainer(), resourcesProvider, menu)
            .add(R.drawable.msg_openin, getString(R.string.FragmentUsernameViewOnFragment), () -> Browser.openUrl(context, info.url))
            .setDrawScrim(false)
            .setOnTopOfScrim()
            .setDimAlpha(0), true));
        header.addView(menu, LayoutHelper.createFrame(40, 40, Gravity.TOP | Gravity.RIGHT, 0, 8, 8, 0));

        final BillingController billing = BillingController.getInstance();
        final String money = billing.formatCurrency(info.amount, info.currency, billing.getCurrencyExp(info.currency), true);
        // the server still names Grams by the old ticker; they're shown as in staking, with the Gram icon
        final boolean grams = "TON".equals(info.crypto_currency) || "GRAM".equals(info.crypto_currency);
        final SpannableStringBuilder boughtFor = new SpannableStringBuilder(grams
            ? WalletStakingUI.gramAmount(WalletStakingUI.formatGrouped(info.crypto_amount), false)
            : billing.formatCurrency(info.crypto_amount, info.crypto_currency));
        if (!TextUtils.isEmpty(money)) {
            final int from = boughtFor.length();
            boughtFor.append(" ≈").append(money);
            boughtFor.setSpan(new ForegroundColorSpanThemable(Theme.key_windowBackgroundWhiteGrayText2, resourcesProvider), from, boughtFor.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        }
        final TableView table = new TableView(context, resourcesProvider);
        final TableView.TableRowTitle[] titleRef = new TableView.TableRowTitle[1];
        table.addRow(getString(R.string.FragmentUsernamePurchased), LocaleController.formatYearMonthDay(info.purchase_date, true), titleRef, null);
        titleRef[0].setMinWidth(dp(102.33f));
        table.addRow(getString(R.string.FragmentUsernameBoughtFor), boughtFor);
        layout.addView(table, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 14, 14, 14, 0));

        final ButtonWithCounterView button = new ButtonWithCounterView(context, resourcesProvider).setRound();
        button.setText(getString(R.string.FragmentUsernameCopy), false);
        button.setOnClickListener(v -> {
            AndroidUtilities.addToClipboard(link);
            BulletinFactory.of(sheet.getContainer(), resourcesProvider).createCopyLinkBulletin().show();
        });
        layout.addView(button, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 48, 14, 14, 14, 8));

        sheet.setCustomView(layout);
        sheet.show();
    }

    /**
     * The username's colour by the name it has in its preview on Fragment, as the gift backdrop of the same look. The scheme
     * doesn't give a username its colour yet: one is picked by the username, the same one every time.
     */
    private static final String[][] USERNAME_COLORS = {
        { "Gold", "Light Olive" },
        { "Yellow", "Amber" },
        { "Light Green", "Malachite" },
        { "Green", "Emerald" },
        { "Teal", "Pacific Cyan" },
        { "Blue", "Navy Blue" },
        { "Violet", "Electric Indigo" },
        { "Rose", "Electric Purple" },
        { "Pink", "Mexican Pink" },
        { "Red", "Fire Engine" },
        { "Dark Red", "Burgundy" },
        { "Orange", "Coral Red" },
        { "Silver", "Steel Grey" },
        { "Pine", "Pine Green" },
        { "Brown", "Chocolate" },
        { "Black", "Black" },
        { "Dark Teal", "Indigo Dye" },
        { "Deep Blue", "Neon Blue" },
        { "Deep Violet", "Grape" },
    };

    /** Centre, edge, pattern and text colours of the username's backdrop. */
    private static int[] usernameColors(String username) {
        final String backdrop = USERNAME_COLORS[Math.floorMod(username.toLowerCase(Locale.ROOT).hashCode(), USERNAME_COLORS.length)][1];
        final int[] colors = Backdrops.colorsOf(backdrop);
        return colors != null ? colors : new int[] { 0xFF7C8BF2, 0xFF5B5FD9, 0xFF3A3DA8, 0xFFDCE0FF };
    }

    /** "@username" over a radial backdrop with a scattered pattern of the collectibles' signs. */
    private static class UsernameHeaderView extends FrameLayout {
        static final int HEIGHT_DP = 198;
        private static final float USERNAME_SIZE_DP = 40;

        /**
         * Sparkles that follow the username: the edge (0 left, 1 right), x from it, y as a part of the letters' height
         * plus dp from their top, size, alpha.
         */
        private static final float[] TEXT_SPARKLES = {
            0, -10.5f, .33f, 0, 5.5f, 0xE6,    0, -12.3f, .99f, 0, 4.5f, 0xE6,
            1, 12.8f, .15f, 0, 3.5f, 0xE6,     1, 11.2f, .79f, 0, 4.5f, 0xE6,
            0, 11.2f, 0, -11, 6, 0x33,         1, -30.5f, 0, -11, 6, 0x33,
        };

        /** x, y on a 360 × 200 card, size, icon (0 sparkle, 1 diamond, 2 crown, 3 plane, 4 star). */
        private static final float[] PATTERN = {
            150, 22, 7, 0,   210, 22, 7, 0,   120, 35, 6, 0,   240, 35, 6, 0,
            181, 42, 20, 1,  114, 56, 17, 2,  246, 56, 17, 3,  15, 59, 15, 3,
            80, 59, 6, 0,    280, 58, 6, 0,   339, 60, 15, 4,  66, 80, 15, 4,
            297, 83, 17, 2,  62, 118, 17, 3,
            299, 124, 18, 1, 45, 129, 6, 0,   316, 130, 6, 0,  27, 152, 13, 1,
            85, 148, 6, 0,   276, 148, 6, 0,  348, 152, 14, 4, 83, 168, 17, 4,
            277, 170, 15, 2, 179, 180, 15, 3,
        };

        private final Paint backgroundPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint sparklePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path clipPath = new Path();
        private final Path sparkle = new Path();
        private final Drawable[] icons = new Drawable[5];
        private final int[] colors;
        private final TextView usernameView;
        private final Rect letterBounds = new Rect();
        private final Rect textBounds = new Rect();
        private final RectF textArea = new RectF();

        UsernameHeaderView(Context context, String username) {
            super(context);
            setWillNotDraw(false);
            colors = usernameColors(username);

            final int[] iconRes = { 0, R.drawable.diamond, R.drawable.filled_crown_on, R.drawable.send_plane_24, R.drawable.star_small_inner };
            for (int i = 1; i < icons.length; ++i) {
                icons[i] = context.getResources().getDrawable(iconRes[i]).mutate();
                icons[i].setColorFilter(new PorterDuffColorFilter(colors[2], PorterDuff.Mode.SRC_IN));
            }
            sparklePaint.setColor(Color.WHITE);

            usernameView = new TextView(context);
            usernameView.setTypeface(AndroidUtilities.getTypeface(AndroidUtilities.TYPEFACE_ROBOTO_EXTRA_BOLD));
            usernameView.setTextColor(Color.WHITE);
            usernameView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, USERNAME_SIZE_DP);
            usernameView.setSingleLine();
            usernameView.setGravity(Gravity.CENTER);
            usernameView.setText("@" + username);
            addView(usernameView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.TOP, 0, 78, 0, 0));

            final TextView subtitleView = new TextView(context);
            subtitleView.setTextColor(colors[3]);
            subtitleView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 14);
            subtitleView.setGravity(Gravity.CENTER);
            subtitleView.setText(getString(R.string.FragmentUsernameCollectible));
            addView(subtitleView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.TOP, 20, 132, 20, 0));
        }

        @Override
        protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
            // a long username shrinks to the card's width keeping the top of its letters in place
            final int available = MeasureSpec.getSize(widthMeasureSpec) - dp(64);
            float size = USERNAME_SIZE_DP;
            usernameView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, size);
            final float width = usernameView.getPaint().measureText(usernameView.getText().toString());
            if (width > available && width > 0) {
                size = Math.max(20, size * available / width);
                usernameView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, size);
            }
            final Paint paint = usernameView.getPaint();
            paint.getTextBounds("k", 0, 1, letterBounds);
            final float lettersTop = -paint.getFontMetrics().top + letterBounds.top;
            usernameView.setTranslationY(lettersTop * (USERNAME_SIZE_DP / size - 1));
            final String text = usernameView.getText().toString();
            paint.getTextBounds(text, 0, text.length(), textBounds);
            super.onMeasure(widthMeasureSpec, heightMeasureSpec);
        }

        @Override
        protected void onSizeChanged(int w, int h, int oldw, int oldh) {
            super.onSizeChanged(w, h, oldw, oldh);
            backgroundPaint.setShader(new RadialGradient(w / 2f, h * .55f, Math.max(w, h) * .6f, colors[0], colors[1], Shader.TileMode.CLAMP));
            final float r = dp(12);
            clipPath.rewind();
            clipPath.addRoundRect(0, 0, w, h + r, r, r, Path.Direction.CW);
        }

        @Override
        protected void dispatchDraw(@NonNull Canvas canvas) {
            canvas.save();
            canvas.clipPath(clipPath);
            canvas.drawRect(0, 0, getWidth(), getHeight(), backgroundPaint);
            final float textWidth = usernameView.getPaint().measureText(usernameView.getText().toString());
            final float left = usernameView.getX() + (usernameView.getWidth() - textWidth) / 2f, right = left + textWidth;
            final float baseline = usernameView.getY() + usernameView.getBaseline();
            // the pattern gives way to a long username
            textArea.set(left + textBounds.left, baseline + textBounds.top, left + textBounds.right, baseline + textBounds.bottom);
            textArea.inset(-dp(4), -dp(4));
            // the card is drawn for a 360dp width, centred on a wider one
            final float dx = (getWidth() - dp(360)) / 2f;
            for (int i = 0; i < PATTERN.length; i += 4) {
                final float cx = dx + dp(PATTERN[i]), cy = dp(PATTERN[i + 1]), half = dp(PATTERN[i + 2]) / 2f;
                final int icon = (int) PATTERN[i + 3];
                if (textArea.intersects(cx - half, cy - half, cx + half, cy + half)) {
                    continue;
                }
                if (icon == 0) {
                    drawSparkle(canvas, cx, cy, half, 0x33);
                } else {
                    icons[icon].setBounds((int) (cx - half), (int) (cy - half), (int) (cx + half), (int) (cy + half));
                    icons[icon].setAlpha(0x44);
                    icons[icon].draw(canvas);
                }
            }
            super.dispatchDraw(canvas);
            final float lettersHeight = -letterBounds.top;
            for (int i = 0; i < TEXT_SPARKLES.length; i += 6) {
                final float x = (TEXT_SPARKLES[i] == 0 ? left : right) + dp(TEXT_SPARKLES[i + 1]);
                final float y = baseline - lettersHeight * (1 - TEXT_SPARKLES[i + 2]) + dp(TEXT_SPARKLES[i + 3]);
                drawSparkle(canvas, x, y, dp(TEXT_SPARKLES[i + 4]) / 2f, (int) TEXT_SPARKLES[i + 5]);
            }
            canvas.restore();
        }

        /** A four-pointed sparkle. */
        private void drawSparkle(Canvas canvas, float cx, float cy, float r, int alpha) {
            final float w = r * .28f;
            sparkle.rewind();
            sparkle.moveTo(cx, cy - r);
            sparkle.quadTo(cx + w * .3f, cy - w * .3f, cx + r, cy);
            sparkle.quadTo(cx + w * .3f, cy + w * .3f, cx, cy + r);
            sparkle.quadTo(cx - w * .3f, cy + w * .3f, cx - r, cy);
            sparkle.quadTo(cx - w * .3f, cy - w * .3f, cx, cy - r);
            sparklePaint.setAlpha(alpha);
            canvas.drawPath(sparkle, sparklePaint);
        }
    }

}

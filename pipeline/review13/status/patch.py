"""Use the current ItemOptions glass and row padding on the real timer popup."""
from pathlib import Path
import shutil,json
root=Path(__file__).resolve().parents[3]
target=root/'.local/create13/gifts/android/TMessagesProj/src/main/java/org/telegram/ui'
assert str(target).startswith(str(root/'.local/create13/gifts/android/'))
path=target/'SelectAnimatedEmojiDialog.java'
old=path.read_text()
anchor='            blurBitmap = bitmap;'
assert old.count(anchor)==1
block="""
            // Keep the native menu items, bindings and duration callbacks.
            // ItemOptions uses a 22dp radius, 8dp edge and 5dp row insets.
            if (menuView != null && org.telegram.messenger.promodemo.PromoDemoEmojiStatusStage2.keepStatusBar()) {
                var source = new org.telegram.utils.glass.source.GlassSourceBitmap();
                source.setBitmap(bitmap);
                menuView.setEdgeRowsInset(AndroidUtilities.dp(5));
                var glass = new org.telegram.ui.Components.blur3.BlurredBackgroundDrawableViewFactory(source)
                    .create(menuView, true)
                    .setColorProvider(org.telegram.ui.Components.blur3.drawable.color.impl.BlurredBackgroundProviderImpl.scrimMenuBackground(resourcesProvider))
                    .setPadding(AndroidUtilities.dp(8))
                    .setHasPadding(true)
                    .setRadius(AndroidUtilities.dp(22));
                menuView.setBackground(glass);
                menuView.addOnLayoutChangeListener((view, l, t, r, b, ol, ot, or, ob) -> {
                    int[] xy = new int[2];
                    view.getLocationOnScreen(xy);
                    org.telegram.ui.Components.blur3.utils.Blur3Utils.checkBitmapSourceMatrixScale(source, contentView);
                    glass.setSourceOffset(xy[0],xy[1]);
                });
            }
"""
if block not in old:
    path.write_text(old.replace(anchor,anchor+block).replace(
        'previewLayout.bottomMargin = Math.max(0, AndroidUtilities.displaySize.y - viewport);',
        'previewLayout.bottomMargin = Math.max(0, AndroidUtilities.displaySize.y - viewport - AndroidUtilities.dp(76));'))
profile=root/'pipeline/review9/droid13/profiles/emoji_status'
target=root/'.local/create13/status/avd/emoji_status'
source=root/'.local/review8/droid13/fresh-20261214-230426-5588/emoji_status'
shutil.copytree(source/'assets',target/'assets',dirs_exist_ok=True)
shutil.copyfile(profile/'profile.android.json',target/'profile.android.json')
take=json.loads((profile/'script.android.json').read_text())
take.update(duration=9.5,frames=570,beats=[b for b in take['beats'] if b['t']<8.85])
(target/'script.android.json').write_text(json.dumps(take,indent=2))

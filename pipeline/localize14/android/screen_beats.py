"""Review 17 inputs for the profile, picker, link and checklist scenes."""
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from stage import PIPE

# The still reaction icons used by the paired iOS clip.
PACK = PIPE/'assets/emoji/REACTIONS + INTERACTIVE 4/REACTIONS + INTERACTIVE'
STILLS = {'highlight0': 'Fire.webp', 'highlight1': 'Star_Eyes.webp'}
ICON_SHARE = .78

# The iOS lock opens on frame 512. Pass B starts at 376 and is on screen from 436.
PASS_B = 376
LOCK_AT = (512-PASS_B)/60.

# An empty profile palette no longer adds its 11.33 dp gutter above the first
# card. Scroll that much less to stop on the same row of gifts.
GIFT_SCROLL = 187-11.33


def still_reactions(folder, profile):
    for name, icon in STILLS.items():
        source = next(PACK.glob(f'*/*/*/{icon}'))
        drawn = Image.open(source).convert('RGBA')
        # Both clients keep a margin around a reaction. The file has none.
        side = round(drawn.width/ICON_SHARE)
        canvas = Image.new('RGBA', (side, side))
        canvas.paste(drawn, ((side-drawn.width)//2,)*2)
        asset = folder/'assets/rx'/icon
        asset.unlink(missing_ok=True)
        canvas.resize((512, 512), Image.LANCZOS).save(asset, lossless=True)
        profile['customEmoji'][name] = 'assets/rx/'+icon


def party_portrait(folder):
    """The portrait which the iOS client draws for the same group: the cake over its two colors."""
    side = 640
    first, last = (np.float32([int(c[i:i+2], 16) for i in (0, 2, 4)]) for c in ('F27AB5', '8B5CF6'))
    y, x = np.mgrid[:side, :side]
    picture = first+(last-first)*((x+y)/(2.*(side-1)))[..., None]
    sheet = Image.new('RGBA', (220, 220))
    font = ImageFont.truetype('/System/Library/Fonts/Apple Color Emoji.ttc', 160)
    ImageDraw.Draw(sheet).text((20, 20), '\N{BIRTHDAY CAKE}', font=font, embedded_color=True)
    # The glyph is premultiplied. Scale its 160 px strike to the 380 pt of the client.
    glyph = np.float32(sheet.crop(sheet.getbbox()))
    height, width = (round(n*380/160) for n in glyph.shape[:2])
    glyph = cv.resize(glyph, (width, height), interpolation=cv.INTER_CUBIC).clip(0, 255)
    top, left = (side-height)//2+6, (side-width)//2
    area = picture[top:top+height, left:left+width]
    area[:] = area*(1.-glyph[..., 3:]/255.)+glyph[..., :3]
    asset = folder/'assets/group-party.png'
    asset.unlink(missing_ok=True)
    Image.fromarray(np.uint8(picture.clip(0, 255)+.5)).save(asset)
    return 'assets/group-party.png'


def apply(folder, name, variant, profile, script):
    clock = profile.setdefault('visualClock', {})
    beats = script['beats']
    if name == 'peer_colors':
        still_reactions(folder, profile)
    elif name == 'gifts':
        next(b for b in beats if b['t'] == 8.4 and b['action'] == 'scroll')['by'] = GIFT_SCROLL
    elif name == 'animated_emoji':
        clock['caretBlink'] = 1
        # The restored sticker appears after its phase is set at 7.10.
        next(b for b in beats if b.get('name') == 'slideReset')['params']['fadeSticker'] = [.09, .26]
    elif name == 'business_links':
        clock['cardTone'] = 1
    elif name == 'message_privacy_legacy' and variant == 'B':
        clock['cardTone'] = 1
        script['idleFrames'] = PASS_B
        beats.append(dict(t=round(LOCK_AT, 4), action='command', name='playPremiumLock', hidden=True))
        beats.sort(key=lambda b: b['t'])
    elif name == 'todo':
        profile['groups'][0]['avatarPath'] = party_portrait(folder)

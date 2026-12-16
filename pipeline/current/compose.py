"""Prepare the current, shorter demo scripts in an isolated copy."""
import json
import hashlib
import shutil
from pathlib import Path
from . import packs, stories, shorter, reactions, demo_look

BASE = Path(__file__).resolve().parent
ART = json.loads((BASE / 'accents.json').read_text())


def read(f):
    return json.loads(f.read_text())


def write(f, obj):
    f.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def art(profile, path, name, ios, key=None):
    item = ART[name]
    src = BASE / item['file']
    if hashlib.sha256(src.read_bytes()).hexdigest() != item['sha256']:
        raise ValueError(name)
    local = 'promo6/' + src.name
    if not ios:
        local = 'assets/' + local
    dst = path.parent / local
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    profile.setdefault('customEmoji', {})[key or name] = str(dst) if ios else local


def travel_posts(profile, path):
    # Use existing demo photos so the profile never opens on an empty Posts skeleton.
    clips = path.parents[1]
    photos = [
        ("infinite_reactions/assets/av/weekend-plans.jpg", 640, 640),
        ("wallpapers/assets/gallery/11-palms.jpg", 1200, 1600),
        ("rich_formatting/assets/photos/dubai-skyline.jpg", 1140, 798),
        ("rich_formatting/assets/photos/louvre-abu-dhabi.jpg", 1280, 853),
        ("quick_replies/assets/eggs-benedict.jpg", 960, 720),
        ("wallpapers/assets/gallery/05-eiffel.jpg", 504, 556),
        ("pm_noforwards/assets/post-3.jpg", 900, 1321),
        ("wallpapers/assets/gallery/12-sunset.jpg", 1200, 1600),
        ("more_upload/assets/nyc-drone-thumb.jpg", 640, 400),
    ]
    posts = []
    for rel, width, height in photos:
        src = clips / rel
        name = 'assets/posts/' + src.name
        dest = path.parent / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        posts.append(dict(path=name, width=width, height=height))
    profile['me']['posts'] = posts


def status(s, profile, path, ios):
    # One short story. Study now, then set a graduation cap for two days.
    for name in ART:
        if name.startswith('status-'):
            art(profile, path, name, ios, 'status-game' if name == 'status-study' else name)
    if not ios:
        travel_posts(profile, path)
    beats = [b for b in s['beats'] if b['t'] < 10.0]
    beats.append(dict(t=10.28, action='command', name='setEmojiStatus',
                      params={'peer': 'me'}, hidden=True))
    beats.append(dict(t=10.96, action='command', name='logGeometry',
                      params=dict(tag='end', label='end'), hidden=True))
    if not ios:
        beats.append(dict(t=11.0, action='end'))
    s.update(duration=11.0, beats=beats, frames=660)
    for k in list(s):
        if k.startswith('_stage') or k in ('_options', '_comment'):
            del s[k]


def colors(s):
    # Let the name, reply stripe, link block and profile settle before the next tap.
    chosen = {'studio.name:r2c4': 72, 'studio.name:r3c1': 142,
              'studio.profile:r1c4': 250, 'studio.profile:r2c6': 320}
    beats = []
    for beat in s['beats']:
        target = beat.get('target', '')
        if target.startswith(('studio.name:', 'studio.profile:')):
            if target not in chosen:
                continue
            beat['t'] = round(chosen[target] / 60.0, 6)
            beat['hidden'] = False
        beats.append(beat)
    if sum(b.get('target') in chosen for b in beats) != len(chosen):
        raise ValueError('Missing colour swatch')
    s['beats'] = beats


def avatar(s, ios, profile, path):
    # skye-reel at its original 60 fps, starting at frame 270. Put its own
    # edits outside the part where the profile video fills the screen.
    if not ios:
        reel = BASE / 'skye-cycle.mp4'
        if hashlib.sha256(reel.read_bytes()).hexdigest() != '952af173d221ef858dc58748bdf4d1776760064033260cba57f813a6503da6d4':
            raise ValueError('Changed avatar loop')
        [skye] = [x for x in profile['contacts'] if x.get('username') == 'skye']
        skye['avatarVideoPath'] = 'assets/' + reel.name
        shutil.copyfile(reel, path.parent / skye['avatarVideoPath'])
    # Keep the eight-second video on its own clock. Open the full portrait sooner.
    for b in s['beats']:
        if b.get('name') == 'avatarHeaderPop':
            b['t'] = 2.62
            b['params'].update(scale=1.64, up=0.34, hold=1.23, down=0.29)
        elif b.get('name') == 'avatarPop':
            if ios:
                b['params'].update(scale=1.94, up=.33, hold=.72, down=.35)
            else:
                b['params'].update(scale=1.62, up=.34)
        elif ios and b.get('name') == 'avatarFlyToChat':
            b['t'] = 2.0
        elif b.get('target') == 'nav.avatar':
            b['t'] = 3.65 if ios else 3.75
            b.pop('note', None)


def apply(root):
    root = Path(root).resolve()
    pipeline = root / 'pipeline'
    if (root / '.git').exists() or '@PROJECT@' in (pipeline / 'tools/env.sh').read_text():
        raise ValueError('Use tools/prepare.py --current on a fresh copy')
    if len({item['sha256'] for item in ART.values()}) != len(ART):
        raise ValueError('Duplicate featured emoji')
    for item in ART.values():
        if hashlib.sha256((BASE / item['file']).read_bytes()).hexdigest() != item['sha256']:
            raise ValueError(item['file'])
    counts = packs.apply(root)
    for key in ('greeting_message','away_message'):
        path = pipeline/'review5-android/clips'/key/'profile.android.json'
        profile = read(path)
        demo_look.apply(key, profile)
        write(path, profile)
    stories.apply(root)
    for ios in (True, False):
        client = pipeline / ('review5-ios' if ios else 'review5-android')
        if ios:
            # Profile v2 settles at 265 pt on the 402-pt capture device after a
            # disclosure or map dismissal. Start there as well for a clean loop.
            for key in ('business_hours', 'business_location'):
                path = client / 'clips' / key / 'ios/script.json'
                scene = read(path)
                scene['start']['scroll'] = 265
                write(path, scene)
        for feature in ['gifts', 'ai_compose', 'emoji_status', 'infinite_reactions', 'animated_emoji', 'peer_colors', 'animated_userpics', 'voice_to_text']:
            folder = client / 'clips' / feature
            pp = folder / ('ios/profile.json' if ios else 'profile.android.json')
            profile = read(pp)
            script = pp.parent / ('script.json' if ios else profile['script'])
            s = read(script)
            if feature == 'gifts':
                shorter.gifts(s, ios)
                if ios:
                    # Floating gifts in V2 cross the name at the start of this crop.
                    # They stay in the grid, where the user chooses a gift.
                    assets = read(client/'takes.json')['gifts']['options']['qr-assets']
                    catalog = root/assets/'qr-studio.json'
                    content = read(catalog)
                    content['pinnedGiftCount'] = 0
                    write(catalog,content)
            elif feature == 'ai_compose':
                shorter.compose(s, ios, profile)
            elif feature == 'emoji_status':
                status(s, profile, pp, ios)
            elif feature == 'peer_colors':
                colors(s)
            elif feature == 'animated_userpics':
                avatar(s, ios, profile, pp)
            elif feature == 'voice_to_text':
                shorter.voice(s, ios)
            elif feature == 'animated_emoji':
                shorter.emoji(s, ios)
                for key in ('party', 'ninny', 'hearteyes'):
                    art(profile, pp, key, ios)
                if not ios:
                    for contact in profile['contacts']:
                        for message in contact.get('messages', []):
                            if 'text' in message:
                                for old, new in [('pack:Telemoji/35','party'), ('pack:NinnyEmoji/1','ninny'), ('pack:Telemoji/18','hearteyes')]:
                                    message['text'] = message['text'].replace('name=' + old + ')', 'name=' + new + ')')
            else:
                for key in ('react-pink-bunny', 'react-duck-tongue', 'react-rainbow-skull', 'big-pink-stareyes', 'hand-yellow'):
                    if key in profile['customEmoji']:
                        art(profile, pp, key, ios)
            if not ios:
                demo_look.apply(feature, profile, s)
            write(pp, profile)
            write(script, s)
    path = pipeline / 'review5-android/recipes.json'
    recipes = read(path)
    for k, n in (('gifts',690), ('ai_compose',720), ('emoji_status', 660), ('animated_emoji', 450), ('voice_to_text', 450)):
        recipes[k].update(frames=n, and_frames=n)
    # Close over the fully loaded opening profile. On this Android build
    # the hidden profile can return with a blank header after the upgrade.
    recipes['gifts'].update(loop=True,dismiss='A:0-632,dismiss:A@632>A@0:633-676:right,A@0:677-689')
    write(path, recipes)
    reactions.apply(root)
    return counts

"""Capture the birthday Froggo pack on an isolated 13.5.1 iOS simulator."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
PIPE = ROOT / '.local/current/pipeline'
WORK = ROOT / '.local/create13/motion'
ARCHIVE = ROOT / '.local/review9/studio/iOS/animated_emoji'
ENV = dict(os.environ, T=str(ROOT / 'clients/ios'), PYTHONDONTWRITEBYTECODE='1')
ENV['PATH'] = os.pathsep.join([str(PIPE / 'bin'), str(Path(sys.executable).parent), ENV['PATH']])


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n')


def record(scene, udid):
    qr = scene / 'qr'
    qr.mkdir(parents=True)
    assets = PIPE / 'clips/animated_emoji/assets/qr-review3'
    manifest = read(assets / 'qr-studio.json')
    packs = manifest['packs']
    old = next(pack for pack in packs if pack['shortName'] == 'FredThePug')
    frog = next(pack for pack in packs if pack['shortName'] == 'FroggoInLove')
    items = frog['emoji']
    items[10], items[15] = items[15], items[10]
    assert Path(items[15]['file']).name == '11_🎂.tgs'
    old.update(title=frog['title'], emoji=items)
    packs.remove(frog)
    # Match the Android script and keep its companion Fox pack immediately
    # after Froggo. The fourth position also preserves the old native tap.
    packs.remove(old)
    packs.insert(3, old)
    for pack in packs:
        for item in pack['emoji']:
            item['file'] = str((assets / item['file']).resolve(strict=True))
    save(qr / 'qr-studio.json', manifest)
    shutil.copyfile(ARCHIVE / 'script.json', scene / 'script.json')
    # Share the supplied sparkle and gift animations between both clients.
    accents = ROOT / '.local/review8/droid13/fresh-20261214-214241-5588/animated_emoji/assets/review8'
    config = read(PIPE / 'review5-ios/clips/animated_emoji/ios/profile.json')
    config['customEmoji'].update(
        sparkles=str((accents / 'sparkles.tgs').resolve(strict=True)),
        gift=str((accents / 'gift.tgs').resolve(strict=True)))
    rows = config['contacts'][0]['messages']
    rows[1]['text'] = rows[1]['text'].replace('[💀]', '[✨]').replace('name=skull', 'name=sparkles')
    rows[2]['text'] = rows[2]['text'].replace('[🍒]', '[🎁]').replace('name=love', 'name=gift')
    profile = scene / 'profile.json'
    save(profile, config)
    out = scene / 'source'
    with (scene / 'record.log').open('w') as log:
        subprocess.run(['zsh', PIPE / 'review5-ios/record.sh', scene, '--profile', profile,
                        '--language', 'en', '--out', out, '--no-install', '--udid', udid,
                        '--qr-assets', qr], env=ENV, stdout=log, stderr=subprocess.STDOUT, check=True)
    shutil.copyfile(out / 'taps.json', scene / 'current-taps.json')
    with (scene / 'normalize.log').open('w') as log:
        subprocess.run([sys.executable, PIPE / 'review5-ios/post/normalize.py', out, '--no-retime',
                        '--allow-bad'], env=ENV, stdout=log, stderr=subprocess.STDOUT, check=True)


def register(edit):
    """Use both message baselines to measure this particular keyboard reset."""
    import cv2 as cv
    import numpy as np
    # Follow 'I almost forgot' until it leaves the upper edge, then the
    # returning 'tomorrow?' row. Both are fully visible on the same pass.
    spans = ((410, 526, 583, 502, 849), (449, 416, 481, 121, 429))
    refs = [(edit.still(n)[a:b, x:y], x, y) for n, a, b, x, y in spans]
    path = []
    handoff = None
    for f in edit.src.frames(edit.geo.crop, 411, 36):
        found = []
        for idx, (ref, left, right) in enumerate(refs):
            first = 300 if idx else 0
            region = f[first:748, left:right]
            score = cv.matchTemplate(region, ref, cv.TM_CCOEFF_NORMED)
            _, confidence, _, (_, line) = cv.minMaxLoc(score)
            found.append(line+first if confidence>.81 else None)
        outgoing, incoming = found
        if outgoing is not None and incoming is not None and outgoing < 145:
            handoff = outgoing-incoming
        if handoff is None and outgoing is None:
            raise ValueError('Missing baseline in the keyboard return')
        path.append(outgoing if handoff is None else incoming+handoff)
    values = np.asarray(path, dtype='f')
    target = cv.GaussianBlur(values, (1, 13), 1.74, borderType=cv.BORDER_REPLICATE).ravel()
    target[:3] -= np.float32([3., 1.5, .4])
    return np.rint(target-values).astype(int)


def clean_date(edit, i, f):
    # Reacquire the actual moving 'Today' pill. Its vertical translation
    # differs from the archived clip by up to one display refresh.
    import numpy as np
    tile = f[:738 if i < 430 else 434, 510:696]
    red, green, blue = tile.transpose(2, 0, 1)
    mask = (green < 166) & (red > 165) & (blue > 125) & (red.astype('f')-green > 32.)
    rows = np.flatnonzero(mask.sum(1)>33)
    if not len(rows):
        return
    top = max(0, int(rows[0])-(1 if i < 423 else 6))
    end = int(rows[-1])+6
    tile[top:end] = edit.wall[top:end]


def controls(edit, i, f):
    """Exchange whole keyboard/arrow and sticker/mic controls on their actual glass."""
    import cv2 as cv
    import numpy as np
    from common import soft

    top = (649, 656, 670, 683, 694, 703, 719)[i-412]
    old = edit.still(410)[642:788, 860:]
    new = edit.still(449)[744:890, 860:]
    t = soft((i-411.)/7.)
    field = cv.addWeighted(old, 1.-t, new, t, 0.)
    # Hide only the narrow glyph strokes while retaining the glass edges.
    # Do not split the keyboard in half at the changing connection.
    y, x = np.ogrid[:146, 860:1206]
    area = np.minimum(np.hypot(x-983., y-85.), np.hypot(x-1122., y-85.))
    mask = soft((55.-area)/10.).astype('f')
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (21, 21))
    blank = cv.morphologyEx(field, cv.MORPH_CLOSE, kernel)
    gain = soft(abs(i-414.5)/3.5)
    face = old if i < 415 else new
    glyph = cv.addWeighted(face, gain, blank, 1.-gain, 0.)
    cv.blendLinear(glyph, field, mask, 1.-mask, field)
    target = f[top:top+146, 860:]
    side = np.broadcast_to(soft((x-860.)/56.), target.shape[:2]).copy().astype('f')
    cv.blendLinear(field, target, side, 1.-side, target)
    if i == 417:
        f[top-14:top+11] = f[top-15:top-14]


def finish(scene):
    os.environ.update(ENV)
    sys.path.insert(0, str(ROOT / 'pipeline/review9/studio'))
    from grade import Grade
    from common import render
    sys.path.insert(0, str(ROOT / 'pipeline/review12'))
    from smile.render import Smile

    dest = scene.parent / 'device'
    dest.mkdir(exist_ok=True)

    class Froggo(Grade):
        def animated_emoji(self, i, f):
            if i == 411:
                self.shift = register(self)
            if i == 417:
                # The scroll arrives early here. The original input highlight
                # would duplicate the one on the independently tracked field.
                f[716:734] = f[714:715]
            if i < 419:
                out = super().animated_emoji(i, f)
                if 412 <= i <= 418:
                    controls(self, i, out)
                return out
            # Reuse the keyboard retiming, replacing only the narrow strip
            # where the date in this new recording follows a different path.
            clean_date(self, i, f)
            strip = f[:768, 510:696].copy()
            result = super().animated_emoji(i, f)
            duration = i-411
            delta = self.shift[duration] if duration < len(self.shift) else 0
            bottom = (716, 724, 730, 735, 738, 740)[min(i-419, 5)]
            result[max(0, delta):bottom, 510:696] = strip[max(0, -delta):bottom-delta]
            return result

    grade = Froggo(scene, dest)
    grade.finish()
    smile = Smile('iOS')
    if not (smile.folder / '054-2.png').exists():
        # Rebuild only in our private scratch area.
        smile.folder = scene.parent / 'smile'
        smile.folder.mkdir(exist_ok=True)
        source = ROOT / 'pipeline/review12/smile/model.swift'
        subprocess.run(['swiftc', '-O', '-suppress-warnings', source, '-o', smile.folder/'make'],
                       check=True)
        subprocess.run([smile.folder/'make', smile.folder], check=True)
    movie = scene.parent / 'animated_emoji.mp4'
    render(grade.output, movie, grade.n, {'taps': []}, smile)
    subprocess.run([sys.executable, PIPE / 'tools/finish_clip.py', 'verify', '--in', movie,
                    '--loop'], check=True)
    # Publish only when the rendered tap rings still match the review metadata.
    taps = read(ROOT / 'pipeline/review12/review/touches.json')['iOS/animated_emoji.mp4']['taps']
    actual = [dict(kind=t['kind'], frame=round(t['t']*60), x=round(t['x']*780/402),
                   y=round((t['y']-271)*780/402)) for t in grade.taps['taps']]
    if actual != taps:
        raise ValueError(f'New shot requires revised touch metadata: {actual!r}')
    target = WORK.parent / 'edits/iOS/animated_emoji.mp4'
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix('.building')
    shutil.copyfile(movie, tmp)
    tmp.replace(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pass_name', nargs='?', default='frog2')
    parser.add_argument('--record', metavar='UDID', help='Record in a new take directory before rendering')
    options = parser.parse_args()
    if not options.pass_name.isidentifier():
        parser.error('Use a simple name for the take directory')
    scene = WORK / options.pass_name / 'animated_emoji'
    if options.record:
        record(scene, options.record)
    finish(scene)

"""Stage the original assets and an isolated Android 13.4.7 profile."""
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[3]
KEY = 'animated_emoji'
PROFILE = ROOT / 'pipeline/review9/droid13/profiles' / KEY
SOURCE = ROOT / '.local/review8/droid13/fresh-20261214-214241-5588' / KEY
SHOT = ROOT / '.local/create13/glass' / KEY


def prepare():
    SHOT.mkdir(exist_ok=True, parents=True)
    shutil.copy(PROFILE / 'script.json', SHOT)
    cfg = json.loads((PROFILE / 'profile.android.json').read_text())
    for pack in cfg['emojiPacks']:
        if pack['shortName'] == 'FredThePug':
            pack['title'] = 'Froggo in Love'
        if pack['shortName'] == 'FroggoInLove':
            pack.update(title='Fox Emoji', shortName='FoxEmoji', dir='assets/fox-characters')
    (SHOT / 'profile.android.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n')
    shutil.copytree(SOURCE / 'assets', SHOT / 'assets',
                    ignore=shutil.ignore_patterns('FredThePug', 'FroggoInLove'))
    # Keep the technical tile IDs used by the original scenario and both
    # launch paths. The actual icons, preview, and selection use one pack.
    old = SOURCE / 'assets/packs6/FredThePug'
    frog = SOURCE / 'assets/packs6/FroggoInLove'
    files = sorted(frog.glob('*.tgs'))
    files[10], files[15] = files[15], files[10]
    target = SHOT / 'assets/packs6/FredThePug'
    target.mkdir()
    assert len(files) == len(list(old.glob('*.tgs'))) == 16
    for path, origin in zip(sorted(old.glob('*.tgs')), files):
        shutil.copy(origin, target / path.name)


if __name__ == '__main__':
    prepare()

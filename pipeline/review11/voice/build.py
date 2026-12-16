"""Replay both English native voice takes and verify the 60 Hz deliverables."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from press import ROOT, Press, START

HERE = Path(__file__).resolve().parent
R9 = ROOT / 'pipeline/review9'
WORK = ROOT / '.local/create11/voice'
OUT = WORK.parent / 'final'
KEY = 'voice_to_text'
IOS_EXIT = (0, -5, -19, -44, -78, -124, -180, -248, -325,
            -413, -509, -612, -720, -838, -944, -1056, -1163)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ios(dest):
    sys.path.insert(0, str(R9 / 'studio'))
    from render import validate
    from grade import Grade
    from common import RAW, PROJ, read

    class Voice(Grade):
        def voice_to_text(self, i, f):
            if not START <= i <= 627:
                return super().voice_to_text(i, f)
            # The screen's actual button, avatar and body colour after the
            # particle effect. Match the paper as the same bubble expands.
            if i == START:
                self.after = self.still(598)
                self.press = Press(self.after, True)
                self.plain = self.after[1510:1647, 461:702].copy()
                self.plain[6:103, 19:235] = self.press.paper
            if i < 552:
                cut = (60, 51, 38, 25, 12, 8, 3, 0)[i - START]
                f[1510+cut:1647, 461:702] = self.plain[cut:]
            elif i <= 585:
                # Suppress the original oversized burst by registering the
                # last clean bubble to the sub-point travel of the caption.
                dy = (8, 6, 5, 4, 3, 2, 1, 1, 1)[i-552] if i < 561 else 0
                f[1280:1490, 396:1032] = self.after[1280-dy:1490-dy, 396:1032]
                f[1490:1809, 396:1032] = self.after[1490:1809, 396:1032]
                f[1510:1647, 461:702] = self.plain
            self.press.show(f, i, IOS_EXIT[i - 611] if i >= 611 else 0)
            return f

    spec = read(R9 / 'studio/takes.json')['iOS/' + KEY]
    local = WORK / 'native' / KEY
    source = RAW / 'iOS' / KEY
    validate(source, spec)
    for rel in spec['sources']:
        f = local / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.is_symlink():
            f.symlink_to(source / rel)
    edit = Voice(local, dest, RAW)
    assert edit.taps['taps'] == spec['contacts']
    edit.finish()
    subprocess.run([sys.executable, PROJ / 'pipeline/tools/finish_clip.py', 'verify',
                    '--in', edit.output, '--taps', local / 'final-taps.json',
                    '--loop', '--status-bar', 'ios', '--sheet', WORK / 'ios.png'], check=True)


def android(dest):
    sys.path.insert(0, str(R9 / 'droid13'))
    import render
    job = json.loads((R9 / 'droid13/manifest.json').read_text())['scenes'][KEY]
    source = ROOT / job['input']
    render.verify(source, job['sources'][job['input']])
    job.pop('sha256')
    render.HERE = HERE
    render.finish(ROOT, KEY, source, job, dest / (KEY + '.mp4'))


def publish():
    old = json.loads((ROOT / 'pipeline/review10/review/touches.json').read_text())
    out = {}
    for platform in ('iOS', 'Android'):
        rel = f'{platform}/{KEY}.mp4'
        out[rel] = dict(old[rel], sha256=sha(OUT / rel))
    (WORK / 'taps.json').write_text(json.dumps(out, indent=2) + '\n')


if __name__ == '__main__':
    WORK.mkdir(exist_ok=True, parents=True)
    if not sys.argv[1:]:
        for platform in ('iOS', 'Android'):
            subprocess.run([sys.executable, __file__, platform], check=True)
        publish()
    elif sys.argv[1:] == ['publish']:
        publish()
    else:
        platform, = sys.argv[1:]
        dest = OUT / platform
        dest.mkdir(exist_ok=True, parents=True)
        {'iOS': ios, 'Android': android}[platform](dest)

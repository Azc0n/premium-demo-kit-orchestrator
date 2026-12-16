"""Replay and verify Android Review 9 from native 60 Hz AVD takes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = Path('pipeline/review5-android')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(2 ** 20), b''):
            h.update(block)
    return h.hexdigest()


def verify(path, expected):
    if not path.is_file():
        raise FileNotFoundError(path)
    current = digest(path)
    if current != expected:
        raise ValueError(f'SHA-256 mismatch for {path} (expected {expected}, got {current})')


def finish(root, scene, source, job, output):
    search = [root / 'pipeline/bin', root / '.local/current/pipeline/bin', Path(sys.executable).parent]
    path = os.pathsep.join([str(p) for p in search] + [os.environ.get('PATH', '')])
    ffmpeg = os.environ.get('FFMPEG') or shutil.which('ffmpeg', path=path)
    if not ffmpeg or not Path(ffmpeg).is_file():
        raise FileNotFoundError('Expected FFmpeg 7.1 on PATH')
    modules = [HERE, root / 'pipeline/review7/android_polish', root / 'pipeline/current']
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, modules)), PYTHONDONTWRITEBYTECODE='1',
               FFMPEG=ffmpeg, PATH=os.pathsep.join((str(Path(ffmpeg).parent), path)),
               ANDROID_SCENE=scene, ANDROID_PROJECT=str(root))
    template = (root / BASE / 'finish.py').read_text()
    hook = '    def finished(i: int, frame: np.ndarray) -> np.ndarray:\n'
    if template.count(hook) != 1:
        raise ValueError('Unexpected finish.py')
    template = template.replace(hook, (
        '    from frames8 import Frames\n'
        '    edit = Frames(os.environ["ANDROID_SCENE"], src, geo, os.environ["ANDROID_PROJECT"])\n'
        + hook + '        frame = edit(i, frame)\n'
    ))
    # The review pass handles the dimming transitions on both picker openings.
    template = template.replace('status_fix = os.path.basename(args.out) == "emoji_status.mp4"', 'status_fix = False')
    # The first contact frame should be reached exactly once for a point tap.
    # The finger paths of long presses and drags remain unchanged.
    hook = '            if not sched:'
    template = template.replace(hook, """            t = tap.frame
            if tap.kind == 'tap' and t in sched and t-2 in sched and (sched[t-1] == sched[t] or
                    (os.environ['ANDROID_SCENE']=='peer_colors' and t in (241,350)) or
                    (os.environ['ANDROID_SCENE']=='saved_tags' and t==481)):
                sched[t-1] = tuple((a+b)*.5 for a,b in zip(sched[t-2], sched[t]))
            if tap.kind=='tap' and t-4 in sched and t in sched and (
                    (os.environ['ANDROID_SCENE']=='peer_colors' and t in (115,241,350)) or
                    (os.environ['ANDROID_SCENE']=='saved_tags' and t in (391,481))):
                for dt in (1,2,3):
                    q=dt/4.
                    sched[t-4+dt]=tuple(a+(b-a)*q for a,b in zip(sched[t-4],sched[t]))
""" + hook)
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        local = Path(tmp)
        code = local / 'stage.py'
        code.write_text(template)
        taps = local / 'touches.json'
        taps.write_text(json.dumps(dict(screen_width_pt=402, screen_height_pt=874,
                                         density=3, timeScale=job['captureScale'],
                                         feature=scene, taps=job['taps'])))
        movie = local / (scene + '.mp4')
        status = [] if scene == 'animated_emoji' else ['--status-bar', 'android']
        extra = ['--dissolve-to-start', str(job['dissolve'])] if job.get('dissolve') else []

        def run(*args):
            subprocess.run([sys.executable, code, *args], env=env, check=True)

        run('finish', '--in', source, '--out', movie, '--region', 'top', '--taps', taps,
            '--frames', str(job['frames']), '--preset', 'fast', '--crf', '12',
            '--seam', 'force', '--allow-seam', *extra)
        run('verify', '--in', movie, '--taps', taps, '--loop', *status)
        if 'sha256' in job:
            verify(movie, job['sha256'])
        movie.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene', nargs='*', help='Feature key(s), default all')
    parser.add_argument('--out', type=Path, default=ROOT / '.local/review9/verified/droid13')
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    index = json.loads((HERE / 'manifest.json').read_text())
    unknown = set(args.scene) - set(index['scenes'])
    if unknown:
        parser.error('Unknown scenes ' + ', '.join(unknown))
    for p, h in index['dependencies'].items():
        verify(ROOT / p, h)
    for k in args.scene or index['scenes']:
        row = index['scenes'][k]
        for p, h in row['sources'].items():
            verify(ROOT / p, h)
        scene_dir = (ROOT / row['input']).parent
        inventory = json.loads((HERE / 'profiles' / k / 'assets.json').read_text())
        for category in ('tgs', 'collectibles'):
            for rel, asset in inventory.get(category, {}).items():
                verify(scene_dir / rel, asset['sha256'])
        dest = args.out.resolve() / (k + '.mp4')
        if not args.verify_only and not dest.exists():
            finish(ROOT, k, ROOT / row['input'], row, dest)
        verify(dest, row['sha256'])
        print('OK', k, row['frames'], row['sha256'])


if __name__ == '__main__':
    main()

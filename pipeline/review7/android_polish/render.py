"""Verify and replay the approved Android Review 7 edits from native AVD takes."""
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
PIPE = ROOT / 'pipeline'
BASE = PIPE / 'review5-android'
INDEX = json.loads((HERE / 'manifest.json').read_text(encoding='utf-8'))


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def verify_file(path, expected):
    if not path.is_file():
        raise FileNotFoundError(path)
    actual = sha256(path)
    if actual != expected:
        raise ValueError(f'Unexpected SHA-256 for {path} (expected {expected}, got {actual})')


def tools_for(scene):
    search = [PIPE / 'bin', ROOT / '.local/current/pipeline/bin', Path(sys.executable).parent]
    path = os.pathsep.join([str(p) for p in search] + [os.environ.get('PATH', '')])
    ffmpeg = os.environ.get('FFMPEG') or shutil.which('ffmpeg', path=path)
    if not ffmpeg or not Path(ffmpeg).is_file():
        raise FileNotFoundError('Set FFMPEG to the ffmpeg 7.1 executable or put it on PATH')
    modules = os.pathsep.join((str(HERE), str(PIPE / 'current')))
    return dict(os.environ, PYTHONPATH=modules, PYTHONDONTWRITEBYTECODE='1',
                FFMPEG=ffmpeg, PATH=os.pathsep.join((str(Path(ffmpeg).parent), path)),
                POLISH_SCENE=scene, POLISH_PROJECT=str(ROOT))


def render(scene, row, output):
    env = tools_for(scene)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        verify_file(output, row['sha256'])
        return
    # Insert the scene-specific frame edit before the native tap rings in
    # the shared finish pipeline. Never write to that shared renderer.
    template = (BASE / 'finish.py').read_text()
    hook = '    def finished(i: int, frame: np.ndarray) -> np.ndarray:\n'
    if template.count(hook) != 1:
        raise ValueError('Unsupported finish.py')
    template = template.replace(hook, (
        '    from edits import Edit\n'
        '    edit = Edit(os.environ["POLISH_SCENE"], src, geo, os.environ["POLISH_PROJECT"])\n'
        + hook + '        frame = edit(i, frame)\n'
    ))
    if scene == 'saved_tags':
        # Let the ring land on touch-down, without holding for an extra
        # frame on the stationary chip or search bar.
        anchor = '            if not sched:'
        if template.count(anchor) != 1:
            raise ValueError('Unsupported tap schedule')
        template = template.replace(anchor, """            t = tap.frame
            if tap.kind == 'tap' and t in (271, 391) and t in sched:
                sched[t-1] = tuple((a+b)*.5 for a,b in zip(sched[t-2], sched[t]))
""" + anchor)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        temp = Path(tmp)
        code = temp / 'finish_edit.py'
        code.write_text(template)
        taps = temp / 'touches.json'
        taps.write_text(json.dumps(dict(screen_width_pt=402, screen_height_pt=874,
                                       density=3, timeScale=row['captureScale'],
                                       feature=scene, taps=row['taps'])))
        movie = temp / output.name
        extra = ['--dissolve-to-start', '3'] if scene == 'animated_emoji' else []
        status = [] if scene == 'animated_emoji' else ['--status-bar', 'android']

        def run(*args):
            subprocess.run([sys.executable, code, *args], env=env, check=True)

        run('finish', '--in', ROOT / row['input'], '--out', movie,
            '--region', 'top', '--taps', taps, '--frames', str(row['frames']),
            '--preset', 'fast', '--crf', '12', '--seam', 'force', '--allow-seam', *extra)
        run('verify', '--in', movie, '--taps', taps, '--loop', *status)
        verify_file(movie, row['sha256'])
        movie.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene', nargs='*', help='Feature key(s). Defaults to all approved edits.')
    parser.add_argument('--out', type=Path, default=ROOT / '.local/review7/verified/android_polish')
    parser.add_argument('--verify-only', action='store_true',
                        help='Verify matching inputs and completed MP4s without rendering')
    args = parser.parse_args()
    scenes = INDEX['scenes']
    if set(args.scene) - set(scenes):
        parser.error('Choose from ' + ', '.join(scenes))
    for name, digest in INDEX['dependencies'].items():
        verify_file(ROOT / name, digest)
    for key in args.scene or list(scenes):
        row = scenes[key]
        for name, digest in row['sources'].items():
            verify_file(ROOT / name, digest)
        dest = args.out.resolve() / (key + '.mp4')
        if not args.verify_only:
            render(key, row, dest)
        verify_file(dest, row['sha256'])
        print(f'OK  {key}  {row["frames"]} frames  {row["sha256"]}', flush=True)


if __name__ == '__main__':
    main()

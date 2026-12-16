"""Regrade Android service bubbles and system chrome from the original AVD takes."""
from pathlib import Path
import argparse
import fcntl
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R9 = ROOT / 'pipeline/review9'
SCRATCH = ROOT / '.local/create10/android'
OUT = ROOT / '.local/create10/final/Android'
CLIPS = ('folder_tags', 'no_ads', 'translations', 'pm_noforwards', 'todo', 'wallpapers')

sys.path.insert(0, str(R9 / 'droid'))
import replay


def install_passes():
    import r8folders
    from neutral_tabs import animate
    r8folders.animate = animate
    from channel_take import channel, SHIFT
    original = replay.grade.adjust
    retarget = replay.grade.retarget

    def targets(key, taps):
        retarget(key, taps)
        if key == 'no_ads':
            for tap in taps['taps']:
                tap['y'] += SHIFT * 402./780.
    replay.grade.retarget = targets

    def adjust(edit, i, frame):
        key = edit.key
        if key == 'no_ads':
            return channel(edit, i)
        if key == 'wallpapers':
            from wallpaper import grade
            return grade(edit, i, frame)
        result = original(edit, i, frame)
        if key == 'translations':
            from bars import header
            return header(edit, i, result)
        if key in ('todo', 'pm_noforwards'):
            from services import service
            return service(edit, i, result)
        return result
    replay.grade.adjust = adjust


def register(out, key, scratch):
    # The player takes pixel coordinates. The old sidecar already has the
    # tap locations after the device crop and native target adjustments.
    name = f'Android/{key}.mp4'
    touches = replay.read(R9 / 'review/touches.json')[name]
    taps = replay.read(scratch / f'{key}.touches.json')['taps']
    assert len(taps) == len(touches['taps'])
    for tap, pixel in zip(taps, touches['taps']):
        if key == 'no_ads':
            pixel['y'] = round(tap['y'] * 780 / 402)
        assert abs(tap['t'] * 60 - pixel['frame']) <= .51
        for axis in 'xy':
            assert abs(tap[axis] * 780 / 402 - pixel[axis]) <= 1.
    touches['sha256'] = replay.sha(out)
    sidecar = scratch / 'taps.json'
    with (scratch / '.taps.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        items = replay.read(sidecar) if sidecar.exists() else {}
        items[name] = touches
        tmp = sidecar.with_suffix('.tmp')
        tmp.write_text(json.dumps(items, sort_keys=True, indent=2) + '\n')
        tmp.replace(sidecar)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clips', nargs='*')
    parser.add_argument('--project', type=Path, default=ROOT / '.local/current')
    parser.add_argument('--bench', type=Path, default=ROOT / '.local/review8/droid/bench')
    parser.add_argument('--scratch', type=Path, default=SCRATCH)
    parser.add_argument('--out', type=Path, default=OUT)
    options = parser.parse_args()
    project, scratch, out = [p.resolve() for p in (options.project, options.scratch, options.out)]
    for p in (scratch, out):
        p.mkdir(exist_ok=True, parents=True)
    replay.configure(project)
    install_passes()
    jobs = replay.read(R9 / 'droid/jobs.json')
    for key in options.clips or CLIPS:
        if key not in CLIPS:
            parser.error(f'Unknown clip {key}')
        batch = options.bench.resolve() / jobs[key]['batch']
        file = scratch / (key + '.mp4')
        replay.render(batch, key, file, scratch, project)
        register(file, key, scratch)
        file.replace(out / file.name)


if __name__ == '__main__':
    main()

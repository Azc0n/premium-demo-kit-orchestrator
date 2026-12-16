"""Replay the three Review 10 iOS edits against the capture archive."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREVIOUS = ROOT / 'pipeline/review9'
ARCHIVE = ROOT / '.local/review9'
PROJECT = ROOT / '.local/current'
WORK = ROOT / '.local/create10/material'
FINAL = WORK.parent / 'final/iOS'
SCENES = {'quick_replies': 600, 'animated_userpics': 480, 'wallpapers': 870}


def read(path):
    return json.loads(path.read_text())


def replay(name, where):
    if name == 'animated_userpics':
        sys.path.insert(0, str(PREVIOUS / 'studio'))
        import render
        import grade
        from portrait_cut import Portrait
        grade.Grade = Portrait
        archive = ARCHIVE / 'studio'
        spec = read(PREVIOUS / 'studio/takes.json')['iOS/' + name]
        source = archive / 'iOS' / name
        render.validate(source, spec)
        render.ios(source, archive, spec, where)
        return
    here = PREVIOUS / 'ios17'
    sys.path.insert(0, str(here))
    from replay import check, JOBS
    job = JOBS[name]
    for rel, digest in job['inputs'].items():
        check(ARCHIVE / 'ios17' / rel, digest)
    # The upstream render module parses its options on import.
    sys.argv = ['render.py', name, job['batch'], job['cut'], '--output', str(where)]
    import render
    if name == 'quick_replies':
        from chat import exit_chat as adjust
    else:
        from sheet import profile_floor as adjust

    class Review10(render.Cut):
        def image(self, i, f):
            if self.key == 'wallpapers' and i == 103:
                # The main pass repeats the opening menu. The native
                # plain profile pass supplies the missing intermediate.
                path = ARCHIVE / 'ios17/takes/plain35/wallpapers/source/take.mp4'
                return render.engine.VideoSource(str(path)).frame(self.crop, i)
            if self.key == 'wallpapers' and i == 157:
                from papers import leave_profile
                from sheet import missed_refresh
                return leave_profile(self, i, missed_refresh(self, f))
            return super().image(i, f)

        def hook(self, src, geo, i, f):
            f = super().hook(src, geo, i, f)
            return adjust(self.still, i, f)

    Review10(name, job['batch'], 'review10').finish()


def publish(name, where):
    source = where / (name + '.mp4')
    target = FINAL / source.name
    ff = PROJECT / 'pipeline/tools/finish_clip.py'
    subprocess.run([sys.executable, ff, 'verify', '--in', source, '--loop'], check=True)
    # The same native viewport, script and touch compositor are used at
    # exactly the original slots. Retain the measured pixel locations.
    key = 'iOS/' + source.name
    taps = read(PREVIOUS / 'review/touches.json')[key]
    taps['sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
    path = WORK / 'taps.json'
    updated = read(path) if path.is_file() else {}
    updated[key] = taps
    temp = WORK / (name + '.new')
    shutil.copyfile(source, temp)
    temp.replace(target)
    temp.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clips', nargs='*', help='Default all three scenes')
    parser.add_argument('--single', choices=SCENES, help=argparse.SUPPRESS)
    options = parser.parse_args()
    where = WORK / 'edits'
    where.mkdir(exist_ok=True, parents=True)
    FINAL.mkdir(parents=True, exist_ok=True)
    if options.single:
        replay(options.single, where)
        return
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env['PATH'] = os.pathsep.join([str(PROJECT / 'pipeline/bin'),
                                   str(Path(sys.executable).parent), env['PATH']])
    for name in options.clips or SCENES:
        if name not in SCENES:
            parser.error('Unexpected scene ' + name)
        subprocess.run([sys.executable, __file__, '--single', name], cwd=WORK, env=env, check=True)
        publish(name, where)


if __name__ == '__main__':
    main()

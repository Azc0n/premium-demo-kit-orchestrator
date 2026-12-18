"""Dry-run localized scripts through the iOS scheduler without launching a device."""
import argparse
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from native import I, P, R, locate, prepare, read, write
from scenario import apply_timeline, scene_path


def compile_fixture(language, scene, folder):
    with tempfile.TemporaryDirectory(dir=folder) as temp, contextlib.redirect_stdout(io.StringIO()):
        dst, _, _ = prepare(language, scene, Path(temp))
        script = read(dst / 'script.json')
        path = scene_path(scene).with_suffix('.motion.json')
        motion = read(path) if path.is_file() else {}
        plan = apply_timeline(script, read(dst / 'profile.json'), motion, scene=scene)
        return dict(scene=language + '/' + scene, lead=script['lead'], deadline=script['duration'] + script['tail'],
                    warmup=plan['warmup'], beats=plan['beats'], motion=motion)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang', default='en', help='Language code or all')
    args = parser.parse_args()
    languages = [r['code'] for r in read(locate('languages.json'))['languages']]
    if args.lang != 'all':
        if args.lang not in languages:
            parser.error('Unknown language')
        languages = [args.lang]
    sources = R / 'clients/ios/submodules/TelegramUI/Sources'
    with tempfile.TemporaryDirectory(dir=I) as folder:
        folder = Path(folder)
        fixtures = []
        for lang in languages:
            for scene in read(P / 'catalog.json'):
                try:
                    fixtures.append(compile_fixture(lang, scene, folder))
                except Exception as exc:
                    raise ValueError(f'Cannot prepare {lang}/{scene}') from exc
        write(folder / 'fixtures.json', fixtures)
        subprocess.run(['xcrun', 'swiftc', sources / 'OfflineDemoTimeline.swift',
                        sources / 'OfflineDemoMotion.swift', P / 'tests/CatalogTests.swift',
                        '-o', folder / 'runner'], check=True)
        subprocess.run([folder / 'runner', folder / 'fixtures.json'], check=True)

"""Dry-run localized scripts through the iOS scheduler without launching a device."""
import argparse
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from native import I, P, R, locate, prepare, read, stage_voice_media, write
from motion import compiled_motion
from scenario import apply_timeline
from direction import CROSS_SCREEN, prepare_story


def compile_fixture(language, scene, folder, motion_profile=None, directed=False):
    with tempfile.TemporaryDirectory(dir=folder) as temp, contextlib.redirect_stdout(io.StringIO()):
        if directed and scene in CROSS_SCREEN:
            dst, _, _ = prepare_story(prepare, language, scene, Path(temp))
        else:
            dst, _, _ = prepare(language, scene, Path(temp))
        script = read(dst / 'script.json')
        profile = read(dst / 'profile.json')
        plan = apply_timeline(script, profile, scene=scene, motion_profile=motion_profile, directed=directed)
        if plan['checks'].get('badgeFlights'):
            from badge_flight import stage
            stage(dst)
        if directed and scene == 'voice_to_text':
            stage_voice_media(dst, profile)
        motion = compiled_motion(script['beats'])
        if directed:
            print(language + '/' + scene, 'script_sha256', plan['script_sha256'], file=sys.stderr)
        return dict(scene=language + '/' + scene, lead=script['lead'], deadline=script['duration'] + script['tail'],
                    nativeDurationScale=script.get('nativeDurationScale', 1),
                    warmup=plan['warmup'], beats=plan['beats'], motion=motion)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang', default='en', help='Language code or all')
    parser.add_argument('--scene', help='Limit the dry run to a single feature')
    parser.add_argument('--motion-profile', help='Apply a shared profile to the entire test catalog')
    parser.add_argument('--directed', action='store_true')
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
            scenes = read(P / 'catalog.json')
            names = {s.split('/')[0] for s in scenes} if args.directed else set(scenes)
            if args.scene and args.scene not in names:
                parser.error(f'Unknown scene {args.scene}')
            for scene in ([args.scene] if args.scene else sorted(names)):
                try:
                    fixtures.append(compile_fixture(lang, scene, folder, args.motion_profile, args.directed))
                except Exception as exc:
                    raise ValueError(f'Cannot prepare {lang}/{scene}') from exc
        write(folder / 'fixtures.json', fixtures)
        subprocess.run(['xcrun', 'swiftc', sources / 'OfflineDemoMotion.swift',
                        P / 'tests/MotionTests.swift', '-o', folder / 'motion'], check=True)
        subprocess.run([folder / 'motion'], check=True)
        subprocess.run(['xcrun', 'swiftc', sources / 'OfflineDemoTimeline.swift',
                        sources / 'OfflineDemoMotion.swift', P / 'tests/CatalogTests.swift',
                        '-o', folder / 'runner'], check=True)
        subprocess.run([folder / 'runner', folder / 'fixtures.json'], check=True)

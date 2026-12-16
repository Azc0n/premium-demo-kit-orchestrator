"""Regenerate the lossless folder highlight from recorded iOS geometry."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def build(project, takes, destination):
    source = takes/'takes/first/folder_tags/source'
    log = (source/'autopilot.log').read_text().splitlines()
    record = next(line.split(' ', 1)[1] for line in log if line.startswith('folderTagsGeometry '))
    geometry = json.loads(record)['folderTags']
    post = project/'pipeline/review5-ios/post'
    sys.path[:0] = [str(post/'folds'), str(post)]
    os.environ['PW'] = str(project)
    os.environ['PATH'] = str(project/'pipeline/bin')+os.pathsep+os.environ['PATH']
    output = destination.resolve()
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        home = Path.cwd()
        try:
            os.chdir(temp)
            Path('geo0.json').write_text(json.dumps(geometry))
            spec = importlib.util.spec_from_file_location('folder_pass', post/'folds/render.py')
            stage = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(stage)

            def state(name, frame):
                if name not in stage.names:
                    return 0
                offset = frame - 31 - 27*stage.names.index(name)
                return offset if 0 < offset < 31 else 0

            stage.state = state
            crop = ('crop=1206:1808:0:0,scale=in_color_matrix=bt709:in_range=tv:'
                    'flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,'
                    'format=rgb24,settb=1/60,setpts=N')
            subprocess.run(['ffmpeg', '-v', 'error', '-threads', '2', '-filter_threads', '1',
                            '-i', source/'take.mp4', '-vf', crop, '-fps_mode', 'passthrough',
                            '-frames:v', '210', '-an', '-f', 'rawvideo', 'clean0.rgb'], check=True)
            stage.write(0)
            shutil.move('iOS/pulse.mov', output)
        finally:
            os.chdir(home)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=ROOT/'.local/current')
    parser.add_argument('--takes', type=Path, default=ROOT/'.local/review7/ios')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    build(args.project.resolve(), args.takes.resolve(), args.out or args.takes/'folder/folds/iOS/pulse.mov')

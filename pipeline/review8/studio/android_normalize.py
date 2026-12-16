"""Recreate the two Android cuts from selected VP9 emulator frames."""
import argparse
from pathlib import Path
import json
import subprocess
import shutil
import tempfile

HERE = Path(__file__).resolve().parent


def expression(frames):
    # Split the filter to avoid FFmpeg's limit on expression depth.
    if len(frames) < 48:
        return '+'.join(f'eq(n,{i})' for i in frames)
    mid = len(frames)//2
    a = expression(frames[:mid])
    b = expression(frames[mid:])
    return f'if(lt(n,{frames[mid]}),{a},{b})'


def normalize(archive, destination):
    table = json.loads((archive/'picks.json').read_text())
    frames = table['picks']
    if frames != sorted(set(frames)) or len(frames) != table['count']:
        raise ValueError('Require one original refresh per frame in order')
    binary = HERE.parents[2]/'.local/current/pipeline/bin/ffmpeg'
    if not binary.exists():
        binary = shutil.which('ffmpeg')
    vf = ("select='" + expression(frames) + "',crop=1206:1809:0:0:exact=1,"
          "scale=780:1170:in_color_matrix=bt601:in_range=tv:"
          "flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,"
          "format=rgb24,settb=1/60,setpts=N")
    destination = destination.resolve()
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        clip = Path(temp)/'cut.mov'
        subprocess.run([binary, '-v', 'error', '-nostdin', '-threads', '3',
                        '-filter_threads', '2', '-i', archive/'raw.webm',
                        '-an', '-vf', vf, '-fps_mode', 'passthrough',
                        '-c:v', 'libx264rgb', '-crf', '0', '-threads', '4',
                        '-preset', 'ultrafast', '-g', '30', '-enc_time_base', '1:60',
                        '-video_track_timescale', '60000', clip], check=True)
        clip.replace(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    normalize(args.archive, args.destination)

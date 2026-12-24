"""Verify all three native transcription rings in a directed voice_to_text MP4."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


CUES = ('voiceText', 'videoText', 'replyText')
FPS = 60
CYCLE = 120


def ring_map(tap):
    # voicets_progress.json traces a 30 pt rounded square. Sample the stroke
    # and both sides of it, avoiding the changing glyph inside the button.
    theta = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    x, y = np.cos(theta), np.sin(theta)
    radius = 15 / (abs(x)**3.6 + abs(y)**3.6)**(1 / 3.6)
    radii = radius + np.array([-2, -.5, 0, .5, 2])[:, None]
    return tuple(((center + radii * axis) * 720 / 402 - .5).astype(np.float32)
                 for center, axis in ((tap['x'], x), (tap['y'], y)))


def coverage(frame, maps, light):
    samples = cv.remap(frame, *maps, interpolation=cv.INTER_LINEAR).astype(np.float32)
    background = (samples[0] + samples[-1]) / 2
    # The round video uses white ink, the two voice bubbles use dark ink.
    contrast = (samples[1:-1] - background) * (1 if light else -1)
    return float(np.mean(contrast.max(axis=0) > 24))


def measure(values, start):
    # Trim Paths in voicets_progress.json covers 1%, 70%, 1% at frames
    # 0, 59, 119 with eased interpolation. Compare the whole envelope so
    # an abrupt cut followed by moving chat content cannot pass as a tail.
    frames = np.arange(CYCLE)
    u = np.where(frames < 59, frames / 59, (119 - frames) / 60)
    expected = .01 + .69 * u**2 * (3 - 2 * u)
    arc = np.asarray(values)
    # Allow for button press feedback at touch-up. Leave the final two frames
    # for the native transition to the transcript.
    check = slice(18, 118)
    error = abs(arc - expected)
    drop = -np.diff(arc[check])
    return dict(release_frame=start, peak_frame=start + int(arc.argmax()),
                peak_pct=round(float(100 * arc.max()), 1),
                tail_pct=round(float(100 * np.median(arc[110:118])), 1),
                max_error_pp=round(float(100 * error[check].max()), 1),
                max_drop_pp=round(float(100 * drop.max()), 1),
                drop_frame=start + check.start + int(drop.argmax()) + 1)


def inspect_progress(video, report=None):
    """Read tap coordinates and release times from a sidecar path or parsed dict."""
    video = Path(video)
    if not isinstance(report, dict):
        report = json.loads((Path(report) if report else video.with_suffix('.json')).read_text())
    taps = [tap for tap in report['taps'] if tap['kind'] == 'tap']
    beats = [beat for beat in report['beats'] if beat['action'] == 'tap']
    if (report['scene'] != 'voice_to_text' or report['fps'] != FPS
            or len(taps) != 3 or tuple(b['cue'] for b in beats) != CUES):
        raise ValueError('Expected the three directed voice_to_text taps at 60 fps')
    starts, maps, traces = {}, {}, {}
    for tap, beat in zip(taps, beats):
        cue = beat['cue']
        starts[cue] = round((tap['t'] + beat['motionDuration']) * FPS)
        maps[cue] = ring_map(tap)
        traces[cue] = []
    with av.open(str(video)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(i, FPS):
                raise ValueError(f'Off-clock sample at frame {i}')
            if (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected a 720 × 1080 export')
            for cue in CUES:
                if 0 <= i - starts[cue] < CYCLE:
                    traces[cue].append(coverage(frame.to_ndarray(format='gray'), maps[cue],
                                                light=cue == 'videoText'))
    if any(len(values) != CYCLE for values in traces.values()):
        raise ValueError('Missing frames in a transcription window')
    results = {cue: measure(traces[cue], starts[cue]) for cue in CUES}
    failed = {cue: stats for cue, stats in results.items()
              if stats['max_error_pp'] > 13 or stats['max_drop_pp'] > 10 or stats['tail_pct'] > 9}
    if failed:
        raise ValueError(f'Incomplete transcription rings: {failed}')
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--report', type=Path, help='Defaults to the adjacent JSON sidecar')
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_progress(args.video, args.report)))
    except ValueError as exc:
        parser.exit(1, f'{exc}\n')

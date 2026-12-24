"""Check the English Disable Sharing export against its capture report."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


def measure(path):
    report = json.loads(path.with_suffix('.json').read_text())
    cues = {b['cue']: b['actual'] for b in report['beats']}
    preview = report['blocked_screenshot']
    corners, seams, travel, menu_edges = [], [], [], []
    album = None
    with av.open(str(path)) as movie:
        for n, frame in enumerate(movie.decode(video=0)):
            if (frame.width, frame.height) != (720, 1080) or frame.pts * frame.time_base != Fraction(n, 60):
                raise ValueError(f'Unexpected dimensions or timestamp at frame {n}')
            t = n / 60
            if cues['restrict'] + .85 < t < cues['confirm'] - .12:
                # Depth of both white arcs below the flat top, excluding the status bar.
                rgb = frame.to_ndarray(format='rgb24')
                for edge in (rgb, rgb[:, ::-1]):
                    top = (edge[84:200, :96].min(axis=2) > 220).argmax(axis=0)
                    corners.append(int(top[0] - np.median(top[76:90])))
            elif cues['dismissOverlays'] - .04 <= t < cues['hideMessages'] - .05:
                # The bottom centre photo stays sharp as the album returns.
                # Use its displacement to follow the shrinking menu's left
                # edge even after the footer has faded into the wallpaper.
                gray = frame.to_ndarray(format='gray')
                if album is None:
                    album = gray[416:555, 195:332].copy()
                response = cv.matchTemplate(gray[193:590, 166:365], album, cv.TM_CCOEFF_NORMED)
                _, score, _, (_, y) = cv.minMaxLoc(response)
                if score < .85:
                    raise ValueError(f'Cannot track the album at frame {n}')
                dy = 416 - (193 + y)
                travel.append(dy)
                centre = 839 - round(dy * 2.1)
                edge = np.diff(gray[centre-7:centre+8, 158:377].mean(axis=0))
                menu_edges.append((159 + int(edge.argmax()), float(edge.max())))
            elif preview['redacted'] <= t < preview['reveal']:
                # At 70% scale the left edge is x=108. Sample wallpaper just
                # inside each edge across the keyboard boundary at 92% height.
                rgb = frame.to_ndarray(format='rgb24')
                y = round(frame.height * .92)
                for edge in (rgb, rgb[:, ::-1]):
                    band = edge[y-1:y+1, 111:119].mean(axis=1)
                    seams.append(float(np.abs(band[1] - band[0]).max()))
    if not corners or not seams or not travel or n + 1 != report['frames']:
        raise ValueError('Missing confirmation sheet, dismissal or screenshot frames')
    if not 170 <= travel[-1] <= 190:
        raise ValueError('Album did not return to its place')
    progress = np.array(travel) / travel[-1]
    # The 394 px glass menu shrinks about its centre while losing opacity.
    # A pause before closing cannot count as visible movement.
    matched = sum(.05 < p < .65 and contrast > 10 and abs(x - (183 + 195 * p)) <= 6
                  for p, (x, contrast) in zip(progress, menu_edges))
    return dict(min_corner_depth_px=min(corners), menu_motion_frames=int(matched),
                album_motion_frames=int(((progress > .05) & (progress < .95)).sum()),
                max_keyboard_seam=round(max(seams), 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    values = measure(parser.parse_args().video)
    print(json.dumps(values))
    if values['min_corner_depth_px'] < 30:
        raise SystemExit('Clipped sheet corners')
    if values['menu_motion_frames'] < 8 or values['album_motion_frames'] < 15:
        raise SystemExit('Abrupt or uncoordinated menu dismissal')
    if values['max_keyboard_seam'] > 16:
        raise SystemExit('Wallpaper discontinuity beside the keyboard')

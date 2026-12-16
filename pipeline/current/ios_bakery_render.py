#!/usr/bin/env python3
"""Render and verify both bakery chats from the i16 simulator masters.

python3 ios_bakery_render.py --project PROJECT --takes TAKES --out DEST
DEST can be a folder (both movies), greeting_message.mp4 or away_message.mp4.
For another filename add --scene. Only the two original take.raw.mp4 files
are required in TAKES/i16/{greeting_message,away_message}/source/.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


SHA256 = {
    'away_message': 'b26f1b5f3cb5f4350e2c04f32081fb129ed7a9a00934642753d38e1fd4f098dd',
    'greeting_message': '7e36d13ec2cf2ad2d4fe2a1c5c1e8512f8e210157d192c8e66fc28d197869146',
}

SEND_FRAME = {
    'away_message': 90,
    'greeting_message': 90,
}

# Zero-based frame numbers in presentation order from the two real VFR
# captures. At send, use the extra recorded positions of the text in flight.
# At the end, keep the raw sticker phase that matches the start. Changes
# in shot length are absorbed while the fully readable reply is at rest.
FRAMES = {
    'away_message': [
        # Sticker and typing
        298, 301, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317,
        318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 328, 330, 331, 333, 334, 336, 337,
        339, 341, 342, 343, 345, 346, 347, 349, 351, 353, 354, 355, 356, 358, 359, 360, 362,
        364, 365, 366, 368, 369, 370, 373, 375, 377, 378, 379, 380, 381, 382, 383, 384, 385,
        387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397, 398, 399, 400, 401, 402, 403,
        404, 405, 406, 407, 412,
        # Two additional phases at send, then the reply
        413, 414, 416, 417, 419, 421, 423, 425, 427, 429, 432, 434, 436, 438, 439, 441, 442,
        443, 444, 445, 446, 448, 449, 450, 451, 453, 454, 455, 456, 457, 460, 464, 465, 466,
        468, 469, 470, 471, 472, 474, 475, 476, 477, 478, 479, 480, 481, 482, 483, 484, 485,
        486, 487, 488, 489, 490, 491, 492, 493,
        # Read, exit and sticker recovery
        *([493] * 91), 494, 496, 497, 498, 499, 500, 502, 504, 506, 508, 510, 512, 514, 516,
        518, 520, 522, 524, 526, 528, 529, 531, 533, 535, 537, 539, 540, 541, 542, 543,
    ],
    'greeting_message': [
        # Sticker and typing
        303, 306, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322,
        323, 324, 325, 326, 327, 328, 329, 330, 331, 332, 333, 334, 336, 337, 338, 339, 340,
        341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 355, 356, 357,
        358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 370, 371, 372, 373, 374,
        375, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392,
        393, 394, 395, 396, 399,
        # Two additional phases at send, then the reply
        402, 403, 405, 407, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418, 419, 420, 421,
        422, 423, 424, 425, 426, 427, 428, 429, 430, 431, 432, 433, 434, 437, 438, 439, 440,
        441, 442, 443, 444, 445, 446, 447, 448, 449, 450, 451, 452, 453, 454, 455, 456, 457,
        458, 459, 460, 461, 462, 463, *([464] * 2),
        # Read, exit and sticker recovery
        *([464] * 91), 465, 466, 467, 468, 469, 470, 471, 473, 474, 476, 478, 480, 481, 483,
        485, 487, 489, 491, 493, 495, 497, 499, 500, 502, 504, 505, 507, 509, 510, 511,
    ],
}


def render(project, takes, output, scene):
    src = takes / 'i16' / scene / 'source/take.raw.mp4'
    if src.resolve() == output.resolve() or hashlib.sha256(src.read_bytes()).hexdigest() != SHA256[scene]:
        raise ValueError('Expected the i16 raw recording for ' + scene + ' and a separate output')
    pipeline = project / 'pipeline'
    sys.path[:0] = [str(pipeline / 'review5-ios/post'), str(pipeline / 'tools')]
    os.environ['PATH'] = str(pipeline / 'bin') + os.pathsep + os.environ['PATH']
    import normalize
    import finish_clip as engine

    mapping = FRAMES[scene]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        normalized = work / 'take.mp4'
        if normalize.encode(str(src), normalize.probe(str(src)), mapping, str(normalized)) != len(mapping):
            raise RuntimeError('Incomplete decode')
        # The original coordinates belong to the 402 pt simulator. Match
        # touch-down to the first visible response in the composer band.
        taps = work / 'taps.json'
        taps.write_text(json.dumps({'screen_width_pt': 402, 'taps': [
            {'kind': 'tap', 'frame': 28 if scene == 'greeting_message' else 27,
             'x': 201, 'y': 575},
            {'kind': 'tap', 'frame': SEND_FRAME[scene], 'x': 371, 'y': 575},
        ]}))
        movie = work / (scene + '.mp4')
        args = engine.build_parser().parse_args([
            'finish', '--in', str(normalized), '--out', str(movie), '--taps', str(taps),
            '--region', 'top', '--frames', '270', '--seam', 'force', '--preset', 'fast',
        ])
        if engine.cmd_finish(args):
            raise RuntimeError('Rendering failed')
        subprocess.run([sys.executable, pipeline / 'tools/finish_clip.py', 'verify',
                        '--in', movie, '--loop', '--status-bar', 'ios', '--taps', taps], check=True)
        movie.replace(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('--project', '--takes', '--out'):
        parser.add_argument(arg, type=Path, required=True)
    parser.add_argument('--scene', choices=SHA256)
    args = parser.parse_args()
    if args.out.suffix.lower() == '.mp4':
        name = args.scene or args.out.stem
        if name not in SHA256:
            parser.error('Specify --scene for an arbitrary filename')
        render(args.project.resolve(), args.takes.resolve(), args.out, name)
    else:
        for name in ([args.scene] if args.scene else SHA256):
            render(args.project.resolve(), args.takes.resolve(), args.out / (name + '.mp4'), name)

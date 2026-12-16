#!/usr/bin/env python3
"""
Build one sprite atlas per Lottie file.

Each frame is rendered at FRAME_SIZE, trimmed to its opaque bounding box,
and packed with MaxRects (best-short-side-fit). The atlas width is searched
over a range of candidates and the variant with the smallest bounding area
wins, so the result is not required to be square.

No metadata is emitted yet - the packer already tracks placements, so adding
a JSON sidecar later is a matter of dumping `placements`.

Requires: pip install rlottie-python pillow numpy

Edit INPUT_DIR / OUTPUT_DIR below to point at your data.
"""

import hashlib
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from rlottie_python import LottieAnimation

# Paths are relative to this script's location.
INPUT_DIR = "../TMessagesProj/src/main/res/raw"
OUTPUT_DIR = "lottie_atlas"

FRAME_SIZE = 128
# Transparent gutter between frames; 0 packs tightest, 1 avoids bilinear bleed.
PADDING = 1
# Reuse a single atlas region for byte-identical frames (loops repeat a lot).
DEDUPE = True
# Allow 90-degree rotation while packing. Off by default: without metadata a
# rotated frame is unusable, and it only buys a few percent on square-ish crops.
ALLOW_ROTATION = False
# How many atlas widths to try before refining around the best one.
WIDTH_CANDIDATES = 64
# Reject layouts that exceed this on either side (GL_MAX_TEXTURE_SIZE headroom).
# Minimal area often means a very tall, narrow strip, so this is a real limit.
MAX_DIMENSION = 4096


class MaxRects:
    """MaxRects bin packer, best-short-side-fit heuristic, unbounded height."""

    def __init__(self, width, height):
        self.width = width
        self.free = [(0, 0, width, height)]

    def insert(self, w, h):
        best = None  # (short_side_leftover, long_side_leftover, x, y, rotated)

        for fx, fy, fw, fh in self.free:
            for rw, rh, rot in ((w, h, False), (h, w, True)) if ALLOW_ROTATION else ((w, h, False),):
                if rw > fw or rh > fh:
                    continue
                leftover_h = fw - rw
                leftover_v = fh - rh
                short = min(leftover_h, leftover_v)
                long_ = max(leftover_h, leftover_v)
                score = (short, long_, fy, fx)
                if best is None or score < best[0]:
                    best = (score, fx, fy, rw, rh, rot)

        if best is None:
            return None

        _, x, y, rw, rh, rot = best
        self._place(x, y, rw, rh)
        return x, y, rw, rh, rot

    def _place(self, x, y, w, h):
        used = (x, y, w, h)
        new_free = []
        for rect in self.free:
            new_free.extend(self._split(rect, used))
        self.free = self._prune(new_free)

    @staticmethod
    def _split(free, used):
        fx, fy, fw, fh = free
        ux, uy, uw, uh = used
        if ux >= fx + fw or ux + uw <= fx or uy >= fy + fh or uy + uh <= fy:
            return [free]

        parts = []
        if uy > fy:
            parts.append((fx, fy, fw, uy - fy))
        if uy + uh < fy + fh:
            parts.append((fx, uy + uh, fw, fy + fh - (uy + uh)))
        if ux > fx:
            parts.append((fx, fy, ux - fx, fh))
        if ux + uw < fx + fw:
            parts.append((ux + uw, fy, fx + fw - (ux + uw), fh))
        return parts

    @staticmethod
    def _prune(rects):
        rects = [r for r in rects if r[2] > 0 and r[3] > 0]
        # Drop any free rect fully covered by another one. Ties are broken by
        # index so two identical rects do not eliminate each other.
        keep = []
        for i, a in enumerate(rects):
            covered = False
            for j, b in enumerate(rects):
                if i == j:
                    continue
                if MaxRects._contains(b, a) and (b != a or j < i):
                    covered = True
                    break
            if not covered:
                keep.append(a)
        return keep

    @staticmethod
    def _contains(outer, inner):
        ox, oy, ow, oh = outer
        ix, iy, iw, ih = inner
        return ox <= ix and oy <= iy and ox + ow >= ix + iw and oy + oh >= iy + ih


def render_frame(anim, index, size):
    img = anim.render_pillow_frame(frame_num=index, width=size, height=size)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    return img


def trim(img):
    """Crop fully transparent borders. Returns None for an empty frame."""
    bbox = img.getbbox()  # getbbox() on RGBA uses the alpha channel
    if bbox is None:
        return None
    return img.crop(bbox)


def collect_tiles(anim, frame_count):
    """Render and trim every frame, optionally collapsing identical ones."""
    tiles = []
    seen = {}

    for i in range(frame_count):
        cropped = trim(render_frame(anim, i, FRAME_SIZE))
        if cropped is None:
            continue

        if DEDUPE:
            key = hashlib.blake2b(cropped.tobytes(), digest_size=16).digest()
            key = (key, cropped.size)
            if key in seen:
                continue
            seen[key] = True

        tiles.append(cropped)

    return tiles


def pack(tiles, width):
    """Try to pack all tiles into the given width. Returns (height, placements)."""
    total_h = sum(t.height + PADDING for _, t in tiles) + PADDING
    packer = MaxRects(width, total_h)

    placements = []
    height = 0
    for idx, tile in tiles:
        spot = packer.insert(tile.width + PADDING, tile.height + PADDING)
        if spot is None:
            return None
        x, y, w, h, rot = spot
        placements.append((idx, x, y, rot))
        height = max(height, y + h)

    return height, placements


def best_layout(tiles):
    """Search atlas widths and keep the one with the smallest bounding area."""
    # Big-first ordering is what makes MaxRects behave.
    order = sorted(range(len(tiles)), key=lambda i: (max(tiles[i].size), tiles[i].width * tiles[i].height), reverse=True)
    ordered = [(i, tiles[i]) for i in order]

    total_area = sum((t.width + PADDING) * (t.height + PADDING) for t in tiles)
    min_width = max(t.width + PADDING for t in tiles)
    max_width = sum(t.width + PADDING for t in tiles)
    ideal = max(min_width, int(math.sqrt(total_area)))

    step = max(1, (max_width - min_width) // WIDTH_CANDIDATES)
    candidates = set(range(min_width, max_width + 1, step))
    candidates.update(range(max(min_width, ideal - 2 * step), min(max_width, ideal + 2 * step) + 1))
    candidates.add(min_width)
    candidates.add(ideal)

    best = None
    for width in sorted(candidates):
        result = pack(ordered, width)
        if result is None:
            continue
        height, placements = result
        if height > MAX_DIMENSION or width > MAX_DIMENSION:
            continue
        area = width * height
        if best is None or area < best[0]:
            best = (area, width, height, placements)

    if best is None:
        return None

    # Refine with a fine sweep around the winning width.
    _, win_w, _, _ = best
    for width in range(max(min_width, win_w - step), min(max_width, win_w + step) + 1):
        result = pack(ordered, width)
        if result is None:
            continue
        height, placements = result
        if height > MAX_DIMENSION or width > MAX_DIMENSION:
            continue
        area = width * height
        if area < best[0]:
            best = (area, width, height, placements)

    return best


def build_atlas(tiles, out_path):
    layout = best_layout(tiles)
    if layout is None:
        return None

    area, width, height, placements = layout
    atlas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for idx, x, y, rot in placements:
        tile = tiles[idx]
        if rot:
            tile = tile.transpose(Image.ROTATE_90)
        atlas.paste(tile, (x, y))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(out_path)

    used = sum(t.width * t.height for t in tiles)
    return width, height, len(tiles), used / float(area)


def process(path, out_root):
    with LottieAnimation.from_file(str(path)) as anim:
        frame_count = max(1, int(anim.lottie_animation_get_totalframe()))
        tiles = collect_tiles(anim, frame_count)

    if not tiles:
        return frame_count, None

    return frame_count, build_atlas(tiles, out_root / f"{path.stem}.png")


def main():
    base = Path(__file__).resolve().parent
    folder = (base / INPUT_DIR).resolve()
    out_root = (base / OUTPUT_DIR).resolve()

    if not folder.is_dir():
        print(f"not a directory: {folder}", file=sys.stderr)
        return 1

    for path in sorted(folder.glob("*.json")):
        try:
            frames, result = process(path, out_root)
        except Exception as exc:  # noqa: BLE001 - report and continue the batch
            print(f"{path.name}: ОШИБКА {exc}")
            continue

        if result is None:
            print(f"{path.name}: {frames} кадров, все пустые - атлас не создан")
            continue

        w, h, tiles, fill = result
        naive = FRAME_SIZE * FRAME_SIZE * frames
        print(
            f"{path.name}: {frames} кадров -> {tiles} тайлов, "
            f"атлас {w}x{h} ({w * h} px, заполнение {fill:.1%}, "
            f"от сетки {naive} px: {w * h / naive:.1%})"
        )

    print(f"\nАтласы: {out_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""spotlight.py - the folder_tags clip's post-production spotlight (both platforms, every language).

    spotlight.py --in take.mp4 --geometry autopilot.log --timeline spotlight.timeline.json --out take.spotlight.mp4
                 [--tag t0] [--frames 210] [--colour Orders=#E53935 ...] [--png-dir frames/] [--preview 20,44,74 --preview-out x.png]

The take is the constant-60 fps intermediate of a still Chats list (1206x2622 for the 402 pt screen; `normalize_take.py`
on iOS, `takes.py` on Android). `--geometry` is the autopilot log (the first `{"event":"geometry",...,"folderTags":{...}}`
line, or the one whose `tag` matches `--tag`; iOS writes it as `folderTagsGeometry {...}`) or a JSON file holding that
object. It carries, in pt/dp of the 402-wide screen (`scale` px per pt, default input width / 402): `statusBar`
[x,y,w,h], optionally `tabStrip` (the folder tabs' capsule) and `header`, `tabs` (each tab's label text `rect`, `title`,
`filter`, `selected`, the folder's `colour`) and `pills` (each tag pill's `rect`, `title` = the folder, `filter`,
`colour`, `more` for "+N"). `--timeline` is the storyboard's frame table (see spotlight.timeline.json); a slot names its
folder by title and, for translated takes, by `tab` index (0 = All) when the title is not in the strip.

What it renders, per frame n of the clip (ease-in-out on every ramp):
  * dim: everything except the status bar band, the inactive tab labels' ink and the pills is blended towards the dim
    colour (white) down to `level` (30 %) over `dim.in`, held, and back over `dim.out`;
  * the inactive tab labels are an ink matte: inside each label's rect the dark pixels are the ink (matte = how far a
    pixel is from the local background towards the darkest pixel), the background under the ink is reconstructed and
    dimmed like its surroundings, and the ink is drawn back at full strength; in a folder's slot the matte is resampled
    about the label's centre (bicubic, exact sub-pixel centre) up to `label.scale` and the ink colour runs from the
    label colour to the folder colour;
  * the pills are kept at full strength inside their rounded footprint (4 pt corner radius); in their folder's slot
    the pill's pixels are resampled about the pill's centre up to `pill.scale` and composited with the grown footprint.
Nothing else is touched, so frames outside the effect are the take's own pixels (the loop seam stays clean).

Output: a new intermediate with the input's size, rate and colour tags (H.264 CRF 14, like the take), for
`finish_clip.py finish --region top --seam force`; `--png-dir` dumps the frames as PNG instead of (or besides) the video.
Only numpy, Pillow and ffmpeg/ffprobe are needed.
"""
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
DECODE_CHAIN = "scale=flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv,format=rgb24"
ENCODE_CHAIN = "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p"
LUMA = np.array([0.299, 0.587, 0.114], dtype=np.float32)


# ----------------------------------------------------------------------------------------------------------------- io

def probe(path):
    out = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=width,height,r_frame_rate,nb_read_frames,color_primaries,color_transfer,color_space,color_range",
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    stream = json.loads(out)["streams"][0]
    stream["frames"] = int(stream.get("nb_read_frames") or 0)
    return stream


def decode_frames(path, width, height):
    """Yields every frame as an HxWx3 uint8 array, with finish_clip.py's exact decode chain."""
    proc = subprocess.Popen([FFMPEG, "-v", "error", "-i", path, "-fps_mode", "passthrough", "-vf", DECODE_CHAIN, "-f", "rawvideo", "-"],
                            stdout=subprocess.PIPE)
    size = width * height * 3
    try:
        while True:
            buf = proc.stdout.read(size)
            if len(buf) < size:
                break
            yield np.frombuffer(buf, np.uint8).reshape(height, width, 3)
    finally:
        # Closed early (--frames) or exhausted: stop the decoder before closing its pipe, so it does not complain.
        proc.kill()
        proc.stdout.close()
        proc.wait()


class Encoder:
    def __init__(self, path, width, height, fps, info):
        colour = [info.get("color_primaries") or "smpte432", info.get("color_transfer") or "iec61966-2-1", info.get("color_space") or "bt709"]
        self.proc = subprocess.Popen([FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (width, height), "-r", fps, "-i", "-",
                                      "-vf", ENCODE_CHAIN, "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
                                      "-color_primaries", colour[0], "-color_trc", colour[1], "-colorspace", colour[2], "-color_range", "tv",
                                      "-x264-params", "colorprim=%s:transfer=%s:colormatrix=%s:range=tv" % tuple(colour),
                                      "-movflags", "+faststart", path], stdin=subprocess.PIPE)

    def write(self, frame):
        self.proc.stdin.write(np.ascontiguousarray(frame, dtype=np.uint8).tobytes())

    def close(self):
        self.proc.stdin.close()
        return self.proc.wait()


# ----------------------------------------------------------------------------------------------------------- inputs

def load_geometry(path, tag=None):
    """The `folderTags` object: from a JSON file, or the matching geometry line of an autopilot log."""
    text = open(path, "r", encoding="utf-8", errors="replace").read()
    stripped = text.lstrip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(stripped)
            if "folderTags" in obj:
                return obj["folderTags"]
            if "tabs" in obj and "pills" in obj:
                return obj
        except ValueError:
            pass
    found = None
    for line in text.splitlines():
        j = line.find("{")
        if j < 0:
            continue
        try:
            obj = json.loads(line[j:])
        except ValueError:
            continue
        if not isinstance(obj, dict) or "folderTags" not in obj:
            continue
        if tag is not None and obj.get("tag") != tag:
            continue
        found = obj["folderTags"]
        if tag is None:
            break
    if found is None:
        raise SystemExit("no geometry line%s in %s" % ("" if tag is None else " tagged %r" % tag, path))
    return found


def hex_rgb(value):
    value = value.strip().lstrip("#")
    return np.array([int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)], dtype=np.float32)


def ease(x, kind="easeInOut"):
    x = min(1.0, max(0.0, x))
    if kind == "linear":
        return x
    if kind == "easeIn":
        return 1.0 - math.cos(x * math.pi / 2.0)
    if kind == "easeOut":
        return math.sin(x * math.pi / 2.0)
    return (1.0 - math.cos(math.pi * x)) / 2.0


class Timeline:
    def __init__(self, spec):
        self.fps = int(spec.get("fps", 60))
        self.frames = int(spec.get("frames", 210))
        self.easing = spec.get("easing", "easeInOut")
        dim = spec.get("dim", {})
        self.dim_level = float(dim.get("level", 0.3))
        self.dim_colour = hex_rgb(dim.get("colour", "#FFFFFF"))
        self.dim_in = [int(v) for v in dim.get("in", [2, 29])]
        self.dim_out = [int(v) for v in dim.get("out", [152, 179])]
        slot = spec.get("slot", {})
        self.grow = int(slot.get("in", 13))
        self.hold = int(slot.get("hold", 3))
        self.shrink = int(slot.get("out", 13))
        self.slots = [{"folder": str(s["folder"]), "start": int(s["start"]), "tab": (int(s["tab"]) if s.get("tab") is not None else None)} for s in spec.get("slots", [])]
        self.label_scale = float(spec.get("label", {}).get("scale", 1.17))
        self.pill_scale = float(spec.get("pill", {}).get("scale", 1.05))
        self.colours = {str(k): v for k, v in spec.get("colours", {}).items()}

    def dim(self, n):
        """0 = untouched, 1 = fully dimmed; frames dim.in[0]..dim.in[1] move in, dim.out[0]..dim.out[1] move out."""
        a, b = self.dim_in
        c, d = self.dim_out
        if n < a - 1:
            return 0.0
        if n <= b:
            return ease((n - (a - 1)) / float(b - (a - 1)), self.easing)
        if n < c - 1:
            return 1.0
        if n <= d:
            return ease((d - n) / float(d - (c - 1)), self.easing)
        return 0.0

    def factor(self, slot, n):
        """The slot's highlight 0..1: frame start-1 at rest, start+in-1 at the peak, held `hold` frames, back to rest `out` frames later."""
        s = slot["start"]
        peak0 = s + self.grow - 1
        peak1 = peak0 + self.hold - 1
        rest = peak1 + self.shrink
        if n < s - 1 or n > rest:
            return 0.0
        if n <= peak0:
            return ease((n - (s - 1)) / float(self.grow), self.easing)
        if n <= peak1:
            return 1.0
        return ease((rest - n) / float(self.shrink), self.easing)

    def slot_frames(self, slot):
        s = slot["start"]
        return s, s + self.grow - 1, s + self.grow + self.hold - 2, s + self.grow + self.hold - 2 + self.shrink


# --------------------------------------------------------------------------------------------------------- elements

def luma(rgb):
    return rgb @ LUMA


def affine_scale(image, scale, centre, resample):
    """`image` (PIL, same size out) scaled by `scale` about `centre` (x, y in its own pixels, sub-pixel)."""
    if abs(scale - 1.0) < 1e-6:
        return image
    cx, cy = centre
    inv = 1.0 / scale
    return image.transform(image.size, Image.AFFINE, (inv, 0.0, cx * (1.0 - inv), 0.0, inv, cy * (1.0 - inv)), resample=resample)


def rounded_rect_mask(width, height, rect, radius):
    """Anti-aliased coverage (HxW float32) of the rounded rectangle `rect` = (x, y, w, h) in pixel coordinates."""
    x, y, w, h = rect
    r = min(radius, w / 2.0, h / 2.0)
    xs = np.arange(width, dtype=np.float32) + 0.5
    ys = np.arange(height, dtype=np.float32) + 0.5
    px = xs[None, :] - (x + w / 2.0)
    py = ys[:, None] - (y + h / 2.0)
    qx = np.abs(px) - (w / 2.0 - r)
    qy = np.abs(py) - (h / 2.0 - r)
    outside = np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2)
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    dist = outside + inside - r
    return np.clip(0.5 - dist, 0.0, 1.0).astype(np.float32)


class Region:
    """A pixel window of the frame: x0, y0 (inclusive) .. x1, y1 (exclusive)."""

    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = int(x0), int(y0), int(x1), int(y1)

    @property
    def width(self):
        return self.x1 - self.x0

    @property
    def height(self):
        return self.y1 - self.y0

    def crop(self, frame):
        return frame[self.y0:self.y1, self.x0:self.x1]

    def clipped(self, other):
        return Region(max(self.x0, other.x0), max(self.y0, other.y0), min(self.x1, other.x1), min(self.y1, other.y1))

    def valid(self):
        return self.width >= 4 and self.height >= 4


class Label:
    """An inactive folder-tab label: its text rect (px floats), the folder colour, the slot (if any)."""

    def __init__(self, entry, scale, max_scale, clip, frame_region, colour_override=None):
        x, y, w, h = [float(v) * scale for v in entry["rect"]]
        self.title = entry.get("title", "?")
        self.rect = (x, y, w, h)
        self.centre = (x + w / 2.0, y + h / 2.0)
        self.filter = entry.get("filter")
        colour = colour_override or entry.get("colour")
        self.colour = hex_rgb(colour) if colour else None
        pad = (max_scale - 1.0) * max(w, h) / 2.0 + 6.0
        region = Region(math.floor(x - pad), math.floor(y - pad), math.ceil(x + w + pad), math.ceil(y + h + pad))
        if clip is not None:
            region = region.clipped(clip)
        self.region = region.clipped(frame_region)
        self.slot = None

    def render(self, frame, out, dim_k, dim_colour, factor, scale, easing):
        """Draws the label into `out` (float32 frame already dimmed) from the take's pixels in `frame`."""
        region = self.region
        if not region.valid():
            return
        src = region.crop(frame).astype(np.float32)
        lum = luma(src)
        # The background: the lightest pixels of the window's top and bottom rows (outside the glyphs); the ink: the
        # darkest pixels of the window.
        border = np.concatenate([src[:2].reshape(-1, 3), src[-2:].reshape(-1, 3)], axis=0)
        bg = np.percentile(border, 60, axis=0).astype(np.float32)
        ink = np.percentile(src.reshape(-1, 3), 1, axis=0).astype(np.float32)
        lb, li = float(luma(bg)), float(luma(ink))
        if lb - li < 24.0:
            return  # no ink here (an empty rect)
        matte = np.clip((lb - lum) / (lb - li), 0.0, 1.0).astype(np.float32)
        matte[matte < 0.04] = 0.0
        # Ink only inside the label's own text rect (+3 px): the window is padded for the grown glyphs, and other dark
        # things inside the padding — the capsule's border where it curves in beside the clipped "Ev" — were taken
        # for ink and stayed undimmed (two ticks above and below the peeking label; stage-2 review, 2026-11-13).
        x, y, w, h = self.rect
        keep = np.zeros_like(matte)
        kx0, ky0 = max(0, int(math.floor(x - region.x0 - 3))), max(0, int(math.floor(y - region.y0 - 3)))
        kx1, ky1 = int(math.ceil(x + w - region.x0 + 3)), int(math.ceil(y + h - region.y0 + 3))
        keep[ky0:ky1, kx0:kx1] = 1.0
        matte *= keep
        # The background under the anti-aliased ink: src = bg (1 - m) + ink m.
        m3 = matte[:, :, None]
        safe = np.clip(1.0 - m3, 0.1, 1.0)
        under = np.where(m3 < 0.9, (src - ink * m3) / safe, bg)
        under = np.clip(under, 0.0, 255.0)
        dimmed_under = dim_colour - dim_k * (dim_colour - under)
        # The grown matte about the label's exact centre, and the ink colour on its way to the folder colour.
        s = 1.0 + (scale - 1.0) * factor
        if s > 1.0:
            cx, cy = self.centre[0] - region.x0, self.centre[1] - region.y0
            image = Image.fromarray(matte)
            matte = np.clip(np.asarray(affine_scale(image, s, (cx, cy), Image.BICUBIC), dtype=np.float32), 0.0, 1.0)
            m3 = matte[:, :, None]
        # Dim inactive tab ink along with the rest of the header so iOS 26 solid-black inactive labels
        # soften into pale grey while the spotlighted colored tab pops crisply (matching REF).
        base_ink = dim_colour - dim_k * (dim_colour - ink)
        colour = base_ink if (self.colour is None or factor <= 0.0) else base_ink + (self.colour - base_ink) * factor
        region.crop(out)[:] = dimmed_under * (1.0 - m3) + colour * m3


class Pill:
    """A tag pill: its background rect (px floats), the folder, the corner radius."""

    def __init__(self, entry, scale, max_scale, frame_region, radius_pt=4.0):
        x, y, w, h = [float(v) * scale for v in entry["rect"]]
        self.rect = (x, y, w, h)
        self.centre = (x + w / 2.0, y + h / 2.0)
        self.title = entry.get("title", "?")
        self.text = entry.get("text", self.title)
        self.filter = entry.get("filter")
        self.more = bool(entry.get("more", False)) or self.filter is None
        self.radius = radius_pt * scale
        pad = (max_scale - 1.0) * max(w, h) / 2.0 + 3.0
        region = Region(math.floor(x - pad), math.floor(y - pad), math.ceil(x + w + pad), math.ceil(y + h + pad))
        self.region = region.clipped(frame_region)
        self.slot = None
        self._mask_cache = {}

    def mask(self, s):
        key = round(s, 4)
        if key not in self._mask_cache:
            region = self.region
            x, y, w, h = self.rect
            cx, cy = self.centre
            rect = (cx - w * s / 2.0 - region.x0, cy - h * s / 2.0 - region.y0, w * s, h * s)
            self._mask_cache[key] = rounded_rect_mask(region.width, region.height, rect, self.radius * s)
        return self._mask_cache[key]

    def render(self, frame, out, factor, scale, shift=0):
        region = self.region
        if not region.valid():
            return
        src = region.crop(frame)
        s = 1.0 + (scale - 1.0) * factor
        if s > 1.0:
            cx, cy = self.centre[0] - region.x0, self.centre[1] - region.y0
            grown = np.asarray(affine_scale(Image.fromarray(src), s, (cx, cy), Image.BICUBIC), dtype=np.float32)
        else:
            grown = src.astype(np.float32)
        m3 = self.mask(s)[:, :, None]
        target = out[region.y0:region.y1, region.x0+shift:region.x1+shift]
        target[:] = grown * m3 + target * (1.0 - m3)


# --------------------------------------------------------------------------------------------------------- the pass

def build_elements(geometry, timeline, width, height, colour_overrides):
    scale = float(geometry.get("scale") or (width / 402.0))
    frame_region = Region(0, 0, width, height)
    status_bar = geometry.get("statusBar") or [0, 0, 402, 0]
    status_bar_px = int(round(float(status_bar[1] + status_bar[3]) * scale))
    clip = None
    if geometry.get("tabStrip"):
        x, y, w, h = [float(v) * scale for v in geometry["tabStrip"]]
        inset = 3.0 * scale  # the lens border inside the strip's view
        clip = Region(math.floor(x + inset), math.floor(y + inset), math.ceil(x + w - inset), math.ceil(y + h - inset))
    colours = dict(timeline.colours)
    colours.update(colour_overrides)

    labels = []
    for entry in geometry.get("tabs", []):
        if entry.get("selected"):
            continue
        override = colours.get(entry.get("title", ""))
        labels.append(Label(entry, scale, timeline.label_scale, clip, frame_region, override))
    pills = [Pill(entry, scale, timeline.pill_scale, frame_region) for entry in geometry.get("pills", [])]

    def matches(name, entry_title):
        return name.strip().lower() == (entry_title or "").strip().lower()

    tab_entries = geometry.get("tabs", [])
    for slot in timeline.slots:
        label = next((l for l in labels if matches(slot["folder"], l.title)), None)
        if label is None and slot.get("tab") is not None:
            # A translated take: the folder by its position in the strip (0 = All), as the Android script's folderIndex.
            entry = next((e for e in tab_entries if e.get("tab") == slot["tab"]), None)
            if entry is not None:
                label = next((l for l in labels if matches(entry.get("title", ""), l.title)), None)
        if label is None:
            raise SystemExit("slot %r: no inactive tab label of that title (or tab index) in the geometry (tabs: %s)" % (slot["folder"], ", ".join(l.title for l in labels)))
        label.slot = slot
        if colours.get(slot["folder"]):
            # the override by the slot's folder name too: a translated take matches its tab by position
            label.colour = hex_rgb(colours[slot["folder"]])
        slot_pills = [p for p in pills if not p.more and ((label.filter is not None and p.filter == label.filter) or matches(slot["folder"], p.title))]
        for p in slot_pills:
            p.slot = slot
        slot["pills"] = slot_pills
        slot["label"] = label
    return scale, status_bar_px, labels, pills


def render_frame(frame, n, timeline, status_bar_px, labels, pills):
    d = timeline.dim(n)
    factors = {id(slot): timeline.factor(slot, n) for slot in timeline.slots}
    if d <= 0.0 and not any(f > 0.0 for f in factors.values()):
        return frame
    k = 1.0 - (1.0 - timeline.dim_level) * d
    src = frame.astype(np.float32)
    out = timeline.dim_colour - k * (timeline.dim_colour - src)
    if status_bar_px > 0:
        out[:status_bar_px] = src[:status_bar_px]
    for label in labels:
        factor = factors[id(label.slot)] if label.slot is not None else 0.0
        label.render(frame, out, k, timeline.dim_colour, factor, timeline.label_scale, timeline.easing)
    # Keep the leading edge on the text grid and retain the native gap between adjacent pills.
    rows = {}
    for pill in pills:
        rows.setdefault(round(pill.rect[1]), []).append(pill)
    for row in rows.values():
        row.sort(key=lambda p:p.rect[0])
        def strength(p):
            return factors[id(p.slot)] if p.slot is not None else 0.0
        if any(strength(p) for p in row):
            x, y, w, h = map(round, row[0].rect)
            end = round(row[-1].rect[0]+row[-1].rect[2])
            out[y-2:y+h+2,x-2:end+2] = 255.
        offset = 0.
        for pill in row:
            factor = strength(pill)
            extra = pill.rect[2] * factor * (timeline.pill_scale-1.)
            pill.render(frame, out, factor, timeline.pill_scale, round(offset + extra/2))
            offset += extra
    return np.clip(out + 0.5, 0.0, 255.0).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--in", dest="inp", required=True, help="the constant-60 fps intermediate (a still take)")
    parser.add_argument("--geometry", required=True, help="autopilot.log with the geometry line, or a JSON file")
    parser.add_argument("--tag", help="which geometry line of the log (default: the first)")
    parser.add_argument("--timeline", required=True, help="spotlight.timeline.json")
    parser.add_argument("--out", help="the new intermediate (.mp4)")
    parser.add_argument("--png-dir", help="also (or instead) write every frame as PNG here")
    parser.add_argument("--frames", type=int, help="number of frames to write (default: the timeline's)")
    parser.add_argument("--colour", action="append", default=[], help="Folder=#RRGGBB highlight colour override (repeatable)")
    parser.add_argument("--preview", help="comma-separated output frame numbers to save as a contact strip")
    parser.add_argument("--preview-out", help="the strip's path (default <out>.preview.png)")
    parser.add_argument("--preview-height", type=int, default=1809, help="rows of the frame kept in the preview (default: the top 603 pt)")
    args = parser.parse_args()
    if not args.out and not args.png_dir:
        parser.error("--out and/or --png-dir")

    timeline = Timeline(json.load(open(args.timeline, "r", encoding="utf-8")))
    geometry = load_geometry(args.geometry, args.tag)
    overrides = {}
    for item in args.colour:
        name, _, value = item.partition("=")
        overrides[name.strip()] = value.strip()

    info = probe(args.inp)
    width, height = int(info["width"]), int(info["height"])
    count = args.frames or timeline.frames
    if info["frames"] and info["frames"] < count:
        print("note: the take has %d frames, the timeline %d; the last frame is held" % (info["frames"], count))
    scale, status_bar_px, labels, pills = build_elements(geometry, timeline, width, height, overrides)
    print("take %dx%d, %s px/pt; status bar %d px; %d inactive labels (%s); %d pills" % (
        width, height, ("%.3g" % scale), status_bar_px, len(labels), ", ".join(l.title for l in labels), len(pills)))
    for slot in timeline.slots:
        s0, peak0, peak1, rest = timeline.slot_frames(slot)
        label = slot["label"]
        print("  %-9s frames %d-%d (peak %d-%d, rest %d): label %s %s, pills %s" % (
            slot["folder"], s0, rest, peak0, peak1, rest, [round(v, 1) for v in label.rect],
            ("#%02X%02X%02X" % tuple(int(v) for v in label.colour)) if label.colour is not None else "(no colour)",
            ", ".join("%s/%s" % (p.text, p.title) for p in slot["pills"]) or "none"))
    print("  dim %d-%d in, %d-%d out, level %.2f" % (timeline.dim_in[0], timeline.dim_in[1], timeline.dim_out[0], timeline.dim_out[1], timeline.dim_level))

    encoder = Encoder(args.out, width, height, info.get("r_frame_rate") or "60", info) if args.out else None
    if args.png_dir:
        os.makedirs(args.png_dir, exist_ok=True)
    previews = [int(v) for v in args.preview.split(",")] if args.preview else []
    preview_frames = {}

    last = None
    written = 0
    frames = decode_frames(args.inp, width, height)
    for n in range(count):
        frame = next(frames, None)
        if frame is None:
            if last is None:
                raise SystemExit("the take has no frames")
            frame = last
        last = frame
        rendered = render_frame(frame, n, timeline, status_bar_px, labels, pills)
        if encoder is not None:
            encoder.write(rendered)
        if args.png_dir:
            Image.fromarray(rendered).save(os.path.join(args.png_dir, "f_%05d.png" % n))
        if n in previews:
            preview_frames[n] = rendered[:args.preview_height].copy()
        written += 1
        if n % 30 == 29:
            print("  %d/%d frames" % (n + 1, count), flush=True)
    code = encoder.close() if encoder is not None else 0
    if code != 0:
        raise SystemExit("ffmpeg failed with %d" % code)
    print("wrote %d frames%s%s" % (written, (" -> " + args.out) if args.out else "", (" and PNGs in " + args.png_dir) if args.png_dir else ""))

    if previews:
        tiles = []
        for n in previews:
            if n not in preview_frames:
                continue
            tile = Image.fromarray(preview_frames[n])
            tile = tile.resize((max(1, tile.width // 3), max(1, tile.height // 3)), Image.LANCZOS)
            tiles.append((n, tile))
        if tiles:
            w = sum(t.width for _, t in tiles) + 8 * (len(tiles) - 1)
            h = max(t.height for _, t in tiles)
            strip = Image.new("RGB", (w, h), (40, 40, 40))
            x = 0
            for _, tile in tiles:
                strip.paste(tile, (x, 0))
                x += tile.width + 8
            path = args.preview_out or ((args.out or args.png_dir.rstrip("/")) + ".preview.png")
            strip.save(path)
            print("preview of frames %s -> %s" % (", ".join(str(n) for n, _ in tiles), path))
    return 0


if __name__ == "__main__":
    sys.exit(main())

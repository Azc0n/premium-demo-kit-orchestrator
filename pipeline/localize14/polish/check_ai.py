"""Check the delivered AI editor clips using their pixels alone, including the tap ring."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2]/".local/locale14/ios/backend")]

import av
import cv2 as cv
import numpy as np

from scene_spec import DIRS, frames

PROJECT = Path(os.getenv("PREMIUM_PROJECT", HERE.parents[2] / ".local/output"))
PLATFORMS = {"ios": "iOS", "android": "android"}
BEFORE, PRESS, SELECTED, REOPENED = 213, 237, 261, 691
cv.setNumThreads(1)


def style_row(bgr, platform):
    """Find the first yellow handshake and use it to locate the translated row."""
    b, g, r = cv.split(bgr.astype(np.int16))
    yellow = (r > 185) & (r - b > 80) & (g - b > 38) & (g > 108)
    band = np.flatnonzero(yellow[529:826, 51:146].sum(1) > 14)
    if not len(band):
        raise ValueError("missing handshake")
    anchor = 529 + (int(band[0]) + int(band[-1])) // 2
    gray = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
    ink = (gray[anchor+25:anchor+69, 43:738] < 163).sum(1)
    starts = np.flatnonzero(ink > 2)
    if not len(starts):
        raise ValueError("missing style labels")
    y = anchor + 27 + int(starts[0])
    x0, step = (116, 109.3) if platform == "ios" else (98, 117)
    labels, icons, centers = [], [], []
    for index in range(6):
        x = x0 + index * step
        cx = round(x)
        centers.append(cx)
        left, right = round(x - step/2), round(x + step/2)
        text = gray[y-4:y+24, left:right] < 165
        cols = np.flatnonzero(text.sum(0) >= 2)
        if len(cols) < 3:
            raise ValueError(f"missing label {index+1}")
        labels.append((int(cols[0])+int(cols[-1]))/2 + left)
        icon = bgr[y-69:y-7, cx-38:cx+38].min(axis=2) < 149
        cols = np.flatnonzero(icon.any(axis=0))
        if len(cols) < 9 or np.count_nonzero(icon) < 80:
            raise ValueError(f"missing icon {index+1}")
        icons.append((int(cols[0])+int(cols[-1]))/2 + cx - 38)
    return dict(y=y, icon_y=anchor, expected=centers, labels=labels, icons=icons)


def android_style_bounds(press, anchor):
    """Measure the style card at the tap, before the selected text reflows."""
    # The first dark row of a Hebrew label can be 14 px lower relative
    # to its icon. The top edge and divider are shared by all six cells.
    # A row median excludes the ring and the animated pictograms.
    gray = cv.cvtColor(press[:, 53:727], cv.COLOR_BGR2GRAY)
    rows = np.median(gray, axis=1)
    top = anchor - 74 + int(np.argmax(np.diff(rows[anchor-75:anchor-31])))
    divider = anchor + 65 + int(np.argmin(rows[anchor+65:anchor+122]))
    if rows[top+2] - rows[top-3] < 8:
        raise ValueError("missing style card top edge")
    if min(rows[divider-3], rows[divider+3]) - rows[divider] < 12:
        raise ValueError("missing divider below styles")
    return top, divider


def tap_position(before, press, platform):
    """Connected component of the blue annulus against the unpressed card."""
    def blue(f):
        return f[:, :, 0].astype(np.int16) - f[:, :, 2]

    delta = blue(press) - blue(before)
    mask = np.uint8(delta[445:928] > 19)
    stats = cv.connectedComponentsWithStats(mask)[2][1:]
    diameter = 200 if platform == "ios" else 171
    hits = [(x+(w-1)/2, y+445+(h-1)/2) for x, y, w, h, area in stats.tolist()
            if abs(w-diameter) < 10 and abs(h-diameter) < 10
            and .28*w*h < area < .86*w*h]
    if len(hits) != 1:
        raise ValueError(f"expected a single blue tap, saw {len(hits)}")
    return hits[0]


def bars(luma):
    # Thin dark element on a brighter surface. Horizontal decimation keeps
    # the unscaled height, including short-lived 3 px indicators.
    band = luma[434:1006, ::4].copy()
    diff = cv.morphologyEx(band, cv.MORPH_BLACKHAT, np.ones((14, 1), "u1"))
    mask = cv.morphologyEx(np.uint8(diff > 10), cv.MORPH_OPEN, np.ones((1, 16), "u1"))
    regs = cv.connectedComponentsWithStats(mask)[2][1:]
    for x, y, w, h, size in regs.tolist():
        if not (3 <= h <= 10 and w >= 39 and size > .60*w*h):
            continue
        part = band[y:y+h, x:x+w]
        level = int(np.median(part))
        # Outside the editor the lines are message borders and keyboard seams.
        if 478 <= y+434 <= 859 and 34 <= level < 205 and part.std() < 23:
            yield [4*x, y+434, 4*w, h, level]


def sustained(candidates):
    """Reject transitory blackhat responses on moving rounded sheet edges."""
    last = []
    events = {}
    for j, current in candidates:
        runs = []
        for x, y, width, h, shade in current:
            start = min((s for s, i, u, v, w in last
                         if j-i == 1 and abs(v-y) <= 8 and abs(u-x) <= 36
                         and abs(width-w) <= 44), default=j)
            runs.append((start, j, x, y, width))
            if j - start >= 2:
                events[start] = {"first": start, "last": j, "x": x, "y": y,
                                 "width": width, "height": h, "luma": shade}
        last = runs
    return list(events.values())


def check(path, platform):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    candidates, still, count = [], {}, 0
    with av.open(str(path)) as video:
        v = video.streams.video[0]
        v.thread_count = 1
        if (v.width, v.height, v.average_rate) != (780, 1170, 60):
            raise ValueError("unexpected dimensions or frame rate")
        for j, frame in enumerate(video.decode(v)):
            count += 1
            if frame.pts is None or frame.pts * v.time_base * 60 != j:
                raise ValueError(f"timebase error at F{j}")
            if 165 <= j <= 460 or 608 <= j <= 934:
                p = frame.planes[0]
                y = np.frombuffer(p, "u1").reshape((-1, p.line_size))[:1170, :780]
                matches = list(bars(y))
                if matches:
                    candidates.append((j, matches))
            if j in (BEFORE, PRESS, SELECTED, REOPENED):
                image = frame.reformat(format="bgr24", src_colorspace="ITU709", dst_colorspace="ITU709")
                still[j] = image.to_ndarray()
    if count != frames("ai_compose", "iOS" if platform == "ios" else "Android"):
        raise ValueError(f"unexpected length {count}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("file changed during verification")
    issues = []
    indicators = sustained(candidates)
    if indicators:
        issues.append("horizontal indicator")
    report = dict(sha256=digest, frames=count, indicators=indicators, issues=issues)
    for j in (BEFORE, SELECTED, REOPENED):
        try:
            row = style_row(still[j], platform)
            report[str(j)] = row
            # The third pictogram moves within the emoji. Labels at rest
            # and after selection have tighter bounds than its silhouette.
            for kind, tolerance in (("icons", 9), ("labels", 9 if j == BEFORE else 4)):
                if any(abs(x-c) > tolerance for x, c in zip(row[kind], row["expected"])):
                    issues.append(f"F{j} misplaced {kind}")
        except ValueError as e:
            issues.append(f"F{j} {e}")
    try:
        x, y = tap_position(still[BEFORE], still[PRESS], platform)
        report["tap"] = [x, y]
        if str(BEFORE) in report:
            row = report[str(BEFORE)]
            if platform == "android":
                top, divider = android_style_bounds(still[PRESS], row["icon_y"])
                report["style_bounds"] = [top, divider]
                ty, tolerance = (top + divider) / 2, 4
            else:
                ty, tolerance = row["y"] + 13, 9
            tx = row["expected"][1]
            report["tap_target"] = [tx, ty]
            if abs(x-tx) > 4 or abs(y-ty) > tolerance:
                issues.append("second tap misses the short style")
    except ValueError as e:
        issues.append(f"F{PRESS} {e}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT/"premium",
                        help="premium directory containing english, russian, etc.")
    parser.add_argument("--code", choices=tuple(DIRS), action="append")
    parser.add_argument("--platform", type=str.lower, choices=tuple(PLATFORMS), action="append")
    parser.add_argument("--partial", action="store_true", help="skip absent files while exporting")
    parser.add_argument("--json", type=Path, help="write per-file observations outside premium")
    args = parser.parse_args()
    records, missing = {}, []
    for code in dict.fromkeys(args.code or DIRS):
        for platform in dict.fromkeys(args.platform or PLATFORMS):
            name = f"{code}/{platform}"
            file = args.root / DIRS[code] / PLATFORMS[platform] / "ai_compose.mp4"
            if not file.is_file():
                missing.append(name)
                continue
            try:
                records[name] = check(file, platform)
            except (ValueError, OSError, IndexError) as e:
                records[name] = {"issues": [str(e)]}
            print(name, ", ".join(records[name]["issues"]) or "OK", flush=True)
    failed = [k for k, v in records.items() if v["issues"]]
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(dict(tracks=records, failed=failed, missing=missing),
                                        ensure_ascii=False, indent=2) + "\n")
    if missing:
        print("missing", *missing)
    print(f"checked {len(records)}, failed {len(failed)}, missing {len(missing)}")
    return int(bool(failed or not records or (missing and not args.partial)))


if __name__ == "__main__":
    raise SystemExit(main())

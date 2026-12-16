"""Track the paid-message labels and their native white lettering through both sends."""
import cv2 as cv
import numpy as np

from upload_check import audit_review


def anchors(frame):
    # Locate the date and one/two-line payment receipt on a clear exposure.
    b, g, r = frame.astype('i2').transpose(2, 0, 1)
    core = ((b < 105) & (g < 211) & (g > 80) & (g-b > 16) & (r < 207) & (g-r > -26))
    _, labels, stats, _ = cv.connectedComponentsWithStats(core.astype('u1'))
    result = []
    for k, (x, y, w, h, area) in enumerate(stats[1:], 1):
        if not (205 < y < 470 and abs(390-x-w/2) < 40 and area > 700 and 25 < h < 95):
            continue
        tile = (labels[y:y+h, x:x+w] == k).astype('u1')
        edge = cv.findContours(tile, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
        cv.drawContours(tile, edge, -1, 1, cv.FILLED)
        inner = cv.erode(tile, np.ones((11, 11), 'u1'), borderType=cv.BORDER_CONSTANT,
                         borderValue=0) > 0
        blue = b[y:y+h, x:x+w]
        ink = inner & (blue > 205)
        if ink.sum() < 45:
            raise ValueError('Missing paid message ink')
        result.append((x, y, w, h, inner & (blue < 113), ink))
    if len(result) != 2:
        raise ValueError('Missing date or payment receipt')
    return result


def checkout_edges(images):
    # At dismissal the last bits of the old dialog must not survive as
    # a diagonal or a narrow white line. Locate the empty band from
    # the settled receipt to account for different localized heights.
    date, receipt = anchors(images[779])
    x, y, w, h = receipt[:4]
    words = images[779][y:y+h, x:x+w:3, 0]
    for i in (684, 685, 686):
        f = images[i]
        m = cv.matchTemplate(f[720:1090, x:x+w:3, 0], words, cv.TM_CCOEFF_NORMED)
        top = 720 + int(m.argmax()) + date[1] - y
        band = f[top-122:top-3, 134:648]
        delta = cv.absdiff(band[4:], band[:-4])
        yield i, int((delta.max(2) > 58).sum())


def measure(images):
    date, receipt = anchors(images[779])
    x, y, w, h = receipt[:4]
    pattern = images[779][y:y+h, x:x+w:3, 0].copy()
    for first, stop in ((685, 824), (833, 961)):
        top = 885
        for i in range(first, stop):
            f = images[i]
            # Match the time-varying scroll in the actual translated text.
            a = max(209, top-194)
            search = f[a:top+194+h, x:x+w:3, 0]
            corr = cv.matchTemplate(search, pattern, cv.TM_CCOEFF_NORMED)[:, 0]
            top = a + int(corr.argmax())
            for j, (left, y0, width, height, fill, ink) in enumerate((date, receipt)):
                row = top + y0 - y
                if j == 0 and first > 800:
                    continue
                b, g, r = f[row:row+height, left:left+width].astype('i2').transpose(2, 0, 1)
                # Exclude the golden stars and their short trails only where
                # they cross the label. Never discard the full exposure.
                gold = ((r > 191) & (r-g > 7) & (g-b > 33)).astype('u1')
                clear = cv.dilate(gold, np.ones((23, 23), 'u1')) == 0
                # At the header the native date slides away independently
                # of the paid message. Stop testing that label alone.
                if j == 0 and row < 258:
                    continue
                field = fill & clear
                letters = ink & clear
                if field.sum() < .22*fill.sum():
                    continue
                level = int(np.median(g[field]))
                contrast = int(np.median(g[letters]))-level if letters.sum() > .35*ink.sum() else None
                dark = (field & (g < 146)).astype('u1')
                area = cv.connectedComponentsWithStats(dark)[2][1:, 4]
                green = int(np.median((g-b)[field]))
                yield i, j, level, green, contrast, int(area.max(initial=0)), float(corr.max())


def payment(images):
    previous, failed, jumps = {}, set(), []
    remnants = dict(checkout_edges(images))
    failed.update(i for i, n in remnants.items() if n > 42)
    counts = [0, 0, 0]
    tones, dark, ink, match = [], [], [], []
    for i, j, level, chroma, contrast, patch, score in measure(images):
        k = j if i < 830 else 2
        counts[k] += 1
        if k in previous and i == previous[k][0]+1:
            step = abs(level-previous[k][1])
            jumps.append(step)
            if step > 34:
                failed.add(i)
        previous[k] = (i, level)
        # The native receipt first opens under a moving mask. Check for
        # abrupt jumps even then, and require the full fill once revealed.
        if i < 689 or 833 <= i < 839:
            continue
        tones.append(chroma)
        dark.append(patch)
        match.append(score)
        # Count unpainted letter interiors as well as horizontal seams.
        if chroma < 58 or patch >= 20 or score < .39:
            failed.add(i)
        if contrast is not None:
            ink.append(contrast)
            if contrast < 31:
                failed.add(i)
    if counts[0] < 110 or counts[1:] != [139, 128] or not ink:
        raise ValueError(f'Incomplete date or payment tracking {counts}')
    return dict(intervals=[[684, 823], [833, 960]], examined=sum(counts[1:])+1,
                maxDialogEdgePx=max(remnants.values()),
                dateSamples=counts[0], receiptSamples=counts[1:],
                maxGreenStep=max(jumps), minGreenBlueDifference=min(tones),
                maxDarkPatchPx=max(dark), minTextContrast=min(ink),
                minMatch=round(min(match), 3), failed=sorted(failed))


if __name__ == '__main__':
    raise SystemExit(audit_review('message_privacy', (684, 960), payment, __doc__))

"""Measure the delivered iOS choreography against fixed, zero-based frame positions."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from scene_spec import DIRS, frames
from continuity import timeline

cv.setNumThreads(1)


def require(test, reason):
    if not test:
        raise ValueError(reason)


def clip(movie, start, stop, size=None):
    movie.set(cv.CAP_PROP_POS_FRAMES, start)
    for index in range(start, stop):
        ok, image = movie.read()
        require(ok, 'Cannot decode frame ' + str(index))
        if size:
            image = cv.resize(image, size, interpolation=cv.INTER_AREA)
        yield image


def userpics(movie, raw):
    # The exposed well travels with the staged chat until the avatar
    # arrives. A second face here produces contrast in an empty button.
    offsets = (45, 36, 28, 23, 18, 12, 8, 6)
    contrast, ring = [], []
    y, x = np.ogrid[-49:49, -49:49]
    radius = np.hypot(x+.5, y+.5)
    annulus = (radius > 39.5) & (radius < 41.)
    for i, frame in enumerate(clip(movie, 137, 159), 137):
        if i < 145:
            cx = 706 + offsets[i-137]
            core = frame[144:190, cx-22:cx+22]
            contrast.append(float(core.std(axis=(0, 1)).max()))
        if i == 144:
            # The final empty exposure includes the bottom of the rim,
            # where an early edge of the video may span only 2–3 pixels.
            empty = frame[118:216, 664:762].mean(2)[radius < 38.1]
            lower = float(np.median(empty) - empty.min())
        if i >= 152:
            slot = frame[118:216, 658:756].mean(2)
            ring.append(float((slot[annulus] > 195).mean()))
    # Detect the profile push separately from the existing video in the avatar.
    a = np.stack(list(clip(movie, 229, 281, (78, 117)))).astype('i2')
    change = np.abs(np.diff(a, axis=0)).mean((1, 2, 3))
    start = int(np.flatnonzero(change > 1.5)[0]) + 230
    tile = a[:, 34:40, 74:76]
    white = ((tile.max(3) - tile.min(3) < 19) & (tile.min(3) > 180)).mean((1, 2))
    # The story rail no longer intersects Back. Detect both kinds of
    # residue: a slice of the button in the rail, or a flat clipped top
    # instead of the complete rounded rim on the moving glass.
    rims, rails = [], []
    for frame in clip(movie, 284, 445):
        gray = frame[:240, 58:106].mean(2)
        rims.append(float(np.abs(gray[148:155, 24:] - gray[234:227:-1, 24:]).mean()))
        rails.append(float(np.abs(gray[120:123, :30] - gray[125:122:-1, :30]).mean()))
    return {'profile_start': start, 'sheet_frames': int((white > .61).sum()),
            'peak_change': round(float(change[11:22].max()), 2),
            'empty_socket_contrast': round(max(contrast), 2),
            'socket_shadow': round(lower, 2), 'landing_ring': round(min(ring), 3),
            'back_rim_error': round(max(rims), 2),
            'story_rail_error': round(max(rails), 2)}


def download(movie, raw):
    f = next(clip(movie, 371, 372))
    pdf = (f[454:610, 98:482].min(2) > 220).mean(1) > .93
    video = (f[614:759, 118:507].max(2) < 90).mean(1) > .9
    return {'pdf_top': 454 + int(np.flatnonzero(pdf)[0]),
            'video_top': 614 + int(np.flatnonzero(video)[0])}


def first_change(movie, start, end, threshold, band=slice(None)):
    a = np.stack([f[band, :, 1] for f in clip(movie, start - 1, end, (144, 216))])
    d = np.abs(np.diff(a.astype('i2'), axis=0)).mean((1, 2))
    return start + int(np.flatnonzero(d > threshold)[0])


def scroll(movie, start, end):
    # A small sticker can still animate during a dropped scroll frame.
    # Measure displacement of the list's tracked corners, excluding the header.
    y = []
    prev = None
    for f in clip(movie, start, end, (260, 390)):
        image = f[89:353, :, 1].copy()
        if prev is not None:
            p = cv.goodFeaturesToTrack(prev, 190, .008, 7)
            q, valid, _ = cv.calcOpticalFlowPyrLK(prev, image, p, None, winSize=(23, 23), maxLevel=2)
            d = q - p
            votes = d[(np.abs(d[..., 0]) < 1.25) & (valid > 0), 1]
            y.append(3. * np.median(votes) if len(votes) else 0.)
        prev = image
    active = start + 1 + np.flatnonzero(np.abs(y) > 1.5)
    return {'scroll_start': int(active[0]), 'scroll_end': int(active[-1]),
            'steps': len(active), 'lost_steps': int(active[-1] - active[0] + 1 - len(active)),
            'peak_step': round(float(-min(y)), 1)}


def reactions(movie, raw):
    from picker import SCROLLS, row_holds
    # During the dismissal a small tap ring can be the only changing area.
    # Measure the interval between the first and last visible panel motion.
    views = np.stack([f[:, :, 1] for f in clip(movie, 330, 355, (144, 216))])
    travel = np.abs(np.diff(views.astype('i2'), axis=0)).mean((1, 2))
    # Motion above 1.3 detects the first small lift. After landing the
    # independent reaction TGS pulses to ~2.5, even in English. Stop at
    # the last broad movement of the panel, before the new TGS takes over.
    active = np.flatnonzero(travel > 1.3)
    sweep = np.flatnonzero(travel > 5.)
    require(len(active) > 7 and len(sweep) >= 6, 'Missing native picker dismissal')
    held = int((travel[active[0]:sweep[-1]+1] < .28).sum())
    picker_holds = sum(len(row_holds(clip(movie, start - 1, end), start))
                       for start, end in SCROLLS)
    return {'flight_stalls': held, 'picker_holds': picker_holds, **scroll(movie, 424, 491)}


def replies(movie, raw):
    return {'suggestions': first_change(movie, 158, 201, .85),
            'sent': first_change(movie, 297, 331, 1.6),
            'received': first_change(movie, 340, 380, 1.5), **scroll(movie, 550, 595)}


def timer(movie, raw):
    # The physical long press may be precompensated. Its visible indicator
    # and the selected 15 native display updates have separate clocks.
    start = json.loads((raw / 'menu-phase.json').read_text())['start']
    press = json.loads((raw / 'review13-taps.json').read_text())['taps'][3]
    require(press['kind'] == 'press', 'Missing visible long press')
    samples = json.loads((raw / 'samples.json').read_text())['mapping'][start:start + 15]
    motion = np.stack([f[310:800:3, 201:611:3, 1] for f in clip(movie, 465, 480)]).astype('i2')
    delta = np.abs(np.diff(motion, axis=0)).mean((1, 2))
    # Dark horizontal traces above a menu item indicate a visible join.
    peaks = [float(abs(np.diff(f[585:609].astype('f'), axis=0)).mean((1, 2)).max())
             for f in clip(movie, 483, 505)]
    return {'hold_frame': round(60 * press['t']), 'hold_ms': round(1000 * press['hold']),
            'pickup_source': start, 'native_steps': int((np.diff(samples) > 0).sum()),
            'moving_steps': int((delta > .1).sum()), 'menu_join': round(max(peaks), 3)}


def gift_tile_edges(frame):
    # Retain the full scan above and through the original y=914 boundary.
    # On lower grids include at least 25 rows from the leading coloured
    # edge. Do not count artwork inside a tile as evidence of a valid edge.
    color = np.ptp(frame[820:930, 50:730], axis=2)
    tiles = 820 + np.flatnonzero((color > 38).mean(1) > .39)
    require(len(tiles) and tiles[0] <= 904, 'Missing profile gift choices')
    top = int(tiles[0])
    tiles = tiles[tiles < max(915, top+25)]
    require(len(tiles) > 15, 'Missing profile gift choices')
    return top, int(np.diff(tiles).max()) - 1


def gift(movie, raw):
    f = next(clip(movie, 441, 442)).astype('i2')
    paper = (f[477:597, 110:670].min(2) > 220).mean(1) > .89
    n = f[613:951:6, 130:474].mean(2)
    column = 138 + int(np.argmin(np.quantile(n, .9, axis=0)))
    rows = (713, 790, 868)
    clear = np.vstack([f[y - 29:y - 18, column:723] for y in rows])
    text = [int((f[y - 13:y + 13, column:614].max(2) < 124).sum()) for y in rows]
    # Exclude the central tap circle from the gap below the table.
    margin = np.hstack((f[995:1018, 35:243], f[995:1018, 538:744]))
    # The unmodified frame before the selection provides the native grid
    # origin in this language. A wrapped caption can put it at y=896,
    # where the moving outline first clears the saturation test at y=902.
    gaps = []
    origins = []
    for frame in clip(movie, 557, 698):
        top, gap = gift_tile_edges(frame)
        origins.append(top)
        gaps.append(gap)
    # A second unplanned start used to push these cells by as much as
    # 122 px before the first visible tap on the adjacent gift tab.
    offsets = []
    for i, frame in enumerate(clip(movie, 729, 742)):
        if i == 0:
            cell = frame[465:625, 230:550]
        result = cv.matchTemplate(frame[464:627], cell, cv.TM_CCOEFF_NORMED)
        _, score, _, (x, _) = cv.minMaxLoc(result)
        require(score > .55, 'Missing first gift row in tab transition')
        offsets.append(230-x)
    expected = [0]*8 + [6, 30, 75, 132, 198]
    return {'gift_row_gap': max(gaps), 'gift_row_travel': int(np.ptp(origins)),
            'grid_error': int(np.max(np.abs(np.subtract(offsets, expected)))),
            'table_top': 477 + int(np.flatnonzero(paper)[0]),
            'blue_traces': int((clear[:, :, 0] - clear[:, :, 2] > 13).sum()),
            'minimum_text_area': min(text), 'footer_ink': int((margin.max(2) < 201).sum())}


def ai_editor(movie, raw):
    samples = json.loads((raw / 'samples.json').read_text())['mapping']
    steps = [samples[i] - samples[i - 1] for start in (186, 646) for i in range(start, start + 8)]
    # The one-line source preview is masked just before the blue More
    # button. Allow room for the mask and check each settled frame until
    # Send, including the intermediate spelling corrections. Both the
    # label's width and its row vary with the translation.
    gaps = []
    for image in clip(movie, 744, 894):
        region = image[570:766, 494:721].astype('i2')
        blue = region[..., 0] - region[..., 2] > 53
        y = int(np.argmax(np.convolve(blue.sum(1), np.ones(37), 'valid'))) + 570
        row = image[y:y+37, :721].astype('i2')
        ink = row[:, 494:, 0] - row[:, 494:, 2] > 53
        label = np.flatnonzero(ink.sum(0) >= 2)
        require(len(label) and ink.sum() >= 60, 'Missing More button')
        edge = 494 + label[0]
        text = row[:, 44:edge-5].max(2) < 178
        glyphs = np.flatnonzero(text.sum(0) >= 2)
        require(len(glyphs) and text.sum() >= 200, 'Missing original text')
        gaps.append(int(edge - (44 + glyphs[-1]) - 1))
    return {'maximum_step': max(steps), 'preview_gap_px': min(gaps)}


def bouquet(movie, raw):
    # The native action pill changes width with its label. Compare its
    # left edge to the actual status line before and after pausing the bot.
    gaps = []
    for index in (124, 356):
        band = next(clip(movie, index, index + 1))[229:323, 30:750].astype('i2')
        blue = band[:, :, 0] - band[:, :, 2] > 120
        button = np.flatnonzero(blue[41:51, 400:615].sum(0) > 6)
        require(len(button) > 10, 'Missing native bot action')
        left = int(button[0]) + 400
        fill = cv.dilate(blue.astype('u1'), np.ones((3, 3), 'u1'))
        text = (band[55:79, :, 1] < 180) & (fill[55:79] == 0)
        ink = np.flatnonzero(text[:, 96:left + 10].sum(0) > 1)
        require(len(ink) > 25, 'Missing bot status')
        gaps.append(left - 96 - int(ink[-1]) - 1)
    # A second composer line would push the newly delivered photograph
    # upward while the message is still being typed. Use this locale's
    # own photograph, since the chat above it can wrap differently.
    fragment = list(clip(movie, 337, 378, (144, 216)))
    target = fragment[0][99:132, 48:90]
    y = []
    for image in fragment:
        _, score, _, (_, row) = cv.minMaxLoc(cv.matchTemplate(image, target, cv.TM_CCOEFF_NORMED))
        require(score > .85, 'Cannot locate the bouquet during composition')
        y.append(row)
    return {'photo_shift': max(y) - min(y), 'bot_status_gap_px': min(gaps)}


def upload(movie, raw):
    from upload_check import compare
    draft = compare(movie, raw)
    # Measure only the moving whale. The progress ring can continue while
    # the sticker repeats a phase, and the captions differ between locales.
    frames = list(clip(movie, 299, 357, (180, 270)))
    sticker = np.stack([cv.cvtColor(f, cv.COLOR_BGR2GRAY)[45:121, 20:108] for f in frames])
    motion = np.abs(np.diff(sticker.astype('i2'), axis=0)).mean((1, 2))
    holds = np.flatnonzero(motion < .8) + 300
    return {'sticker_steps': len(motion) - len(holds),
            'aligned_holds': int(np.array_equal(holds, [303, 317, 330, 344])), **draft}


def contact(movie, raw):
    # The first green column belongs to the chat sliding above the portrait.
    x = []
    for image in clip(movie, 688, 714, (180, 270)):
        tile = image[51:105].astype('i2')
        green = ((tile[..., 1] - tile[..., 2] > 18) & (tile[..., 1] > 136)).mean(0) > .85
        x.append(int(np.flatnonzero(np.r_[green, True])[0]))
    onset = int(np.flatnonzero(np.array(x) < 175)[0] + 688)
    center = int(np.flatnonzero(np.array(x) <= 90)[0] + 688)
    steps = -np.diff(x[onset-689:onset+12-688])
    return {'chat_start': onset, 'chat_center': center, 'chat_steps': int((steps > 0).sum()),
            'max_step': int(max(steps))}


def opening_crossing(movie, tags):
    from adjacent import opening_positions
    panels = np.stack([cv.cvtColor(f, cv.COLOR_BGR2GRAY) for f in clip(movie, 62, 96, (180, 270))])
    path = opening_positions(panels, tags)
    available = np.flatnonzero(path[:15] > 0)
    require(len(available) >= 4, 'Cannot track the opening panel')
    edge = 80 if tags else 115
    nearest = min(available, key=lambda i: abs(path[i]-edge))
    require(abs(path[nearest]-edge) < 20, 'Opening skipped the middle of the screen')
    return int(nearest) + 62


def links(movie, raw):
    # At 40x60, a new Arabic character may be invisible to the global
    # motion test. Measure the composer itself at its encoded resolution.
    previous = None
    active = []
    for f in clip(movie, 122, 162):
        image = f[850:1140, 116:643]
        if previous is not None:
            active.append((cv.absdiff(image, previous).max(2) > 36).sum() >= 16)
        previous = image.copy()
    gap = np.diff(np.r_[-1, np.flatnonzero(active), len(active)]).max() - 1
    chat = np.stack([frame[118:161, 23:107, 1] for frame in clip(movie, 366, 380, (130, 195))])
    travel = np.abs(np.diff(chat.astype('i2'), axis=0)).mean((1, 2))
    for i, image in enumerate(clip(movie, 206, 227), 206):
        if np.mean(image[544:590:3, ::6, 1] < 115) > .5:
            return {'editor_crossing': opening_crossing(movie, False), 'page_midpoint': i, 'typing_frames': int(sum(active)), 'typing_pause': int(gap),
                    'panel_steps': int((travel > 1.).sum())}
    raise ValueError('Teleport page did not cross the editor')


def recording(movie, raw):
    """Follow the record button into the sent message, next to the returning microphone."""
    disc, mic = [], []
    for image in clip(movie, 379, 430):
        b, g, r = image[850:1170, 250:780].astype('i2').transpose(2, 0, 1)
        fill = ((b - g > 52) & (r - g > 22) & (g < 132)).astype('u1')
        # The round button is the largest solid purple shape in every frame.
        # Close the thin white glyph that can cut it in half as it changes.
        solid = cv.erode(cv.morphologyEx(fill, cv.MORPH_CLOSE, np.ones((9, 9), 'u1')), np.ones((5, 5), 'u1'))
        disc.append(int(cv.connectedComponentsWithStats(solid)[2][1:, 4].max(initial=0)))
        # White on the button while recording, black in its own glass later.
        area = image[1092:1140, 708:745].astype('i2')
        mic.append(int(((area.max(2) < 125) | (area.min(2) > 226)).sum()))
    # The rim of the departing button covers the microphone for a moment.
    hidden = longest = 0
    for ink in mic:
        hidden = hidden+1 if ink < 60 else 0
        longest = max(longest, hidden)
    return {'record_button_px': min(disc), 'microphone_gap': longest, **scroll(movie, 600, 660)}


def soft_edge(movie, raw):
    """Rows fade out gradually under the privacy title, on the native 69-step scroll."""
    steps, above = [], []
    previous = None
    for image in clip(movie, 148, 222):
        strip = image[:, 620:736, 1]
        rows = cv.resize(image[260:1000, 60:400, 1], (85, 740), interpolation=cv.INTER_AREA)
        if previous is not None:
            match = cv.matchTemplate(previous, rows[60:-160], cv.TM_CCOEFF_NORMED)[:, 0]
            steps.append(int(match.argmax()) - 60)
        previous = rows
        # Values and arrows of the rows stay readable as soft shapes above
        # the title. A painted header leaves this band perfectly flat.
        above.append(float(np.ptp(strip[104:136].astype('f'), axis=1).mean()))
    moving = [x for x in steps if x > 0]
    return {'scroll_steps': len(moving), 'scroll_reverse': sum(x < 0 for x in steps),
            'peak_step': max(steps), 'rows_above_title': round(float(np.quantile(above[25:], .8)), 1)}


# Intervals where the moving history crosses the stationary native glass.
EDGE_SWEEPS = {
    'infinite_reactions': (444, 478),
    'business_bots': (127, 148),
    'quick_replies': (565, 590),
    'voice_to_text': (611, 648),
}


def history_edges(movie, name):
    # Changes inside the glass distinguish moving content from a frozen
    # wallpaper. Fine vertical strokes below the composer distinguish
    # the native alpha fade from the old full-width simulator blur. The
    # strip is outside both glass capsules and inside the video raster.
    title = slice(234, 312) if name == 'business_bots' else slice(125, 209)
    regions = (title, slice(1090, 1140), slice(1158, 1168))
    rows = [[frame[r, 182:604, 1].copy() for r in regions]
            for frame in clip(movie, *EDGE_SWEEPS[name])]
    header, field, bottom = [np.stack(band).astype('i2') for band in zip(*rows)]
    def motion(region):
        return round(float(np.ptp(region, axis=0).mean()), 2)
    result = {'header_motion': motion(header), 'input_motion': motion(field),
              'below_input_motion': motion(bottom),
              'below_input_detail': int(np.quantile(np.abs(np.diff(bottom, axis=2)), .998))}
    if name == 'business_bots':
        # A short message may reach only the bottom of the bot banner.
        # Measure the pixels whose values went beyond *both* endpoints
        # during the slide. Crossfading two static headers fails this test.
        travel = np.ptp(header, axis=0)
        result['header_motion'] = round(float(np.quantile(travel, .90)), 2)
        result['header_crossing_px'] = int((travel - np.abs(header[-1] - header[0]) > 7).sum())
    return result


def arrival(movie, start):
    # The new message rises across the last six unobstructed rows just
    # above the input. Include the whole entrance, even when the bubble
    # settles with a clear gap. Exclude control icons and stationary text.
    band = np.stack([f[1069:1075, 55:650, 1].copy()
                     for f in clip(movie, start, start + 16)]).astype('i2')
    return {'arrival_motion': round(float(np.ptp(band, axis=0).mean()), 2),
            'arrival_detail': int(np.quantile(np.abs(np.diff(band, axis=2)), .998))}


def checklist(movie, raw):
    readings = arrival(movie, 362)
    # Every completion has a separate, white, 26-27 px native check.
    # When the RTL layout places text in its reserved space, the bright
    # glyphs touch the check or fill the gap beside it.
    counts = []
    for frame in clip(movie, 485, 491):
        white = (frame[:, :, 1] >= 220).astype('u1')
        components = cv.connectedComponentsWithStats(white)[2][1:]
        clear = [y for x, y, w, h, pixels in components
                 if 10 < x < 345 and 400 < y < 1060 and 25 <= w <= 28
                 and 25 <= h <= 28 and 470 <= pixels <= 545
                 and not white[y:y + h, x + w:x + w + 4].any()]
        counts.append(len(clear))
    return dict(readings, separate_checks=min(counts))


CHECKS = {
    'greeting_message': (lambda movie, _: arrival(movie, 122),
                         {'arrival_motion': (20., 255.), 'arrival_detail': (34, 255)}),
    'away_message': (lambda movie, _: arrival(movie, 122),
                     {'arrival_motion': (20., 255.), 'arrival_detail': (30, 255)}),
    'todo': (checklist, {'arrival_motion': (8., 255.), 'arrival_detail': (14, 255),
                         'separate_checks': 5}),
    'message_privacy_legacy': (soft_edge, {'scroll_steps': (58, 70), 'scroll_reverse': 0,
                                           'peak_step': (24, 38), 'rows_above_title': (2., 255.)}),
    'voice_to_text': (recording,
                      {'record_button_px': (1500, 60000), 'microphone_gap': (0, 2), 'scroll_start': 612, 'scroll_end': 638, 'steps': 27,
                       'lost_steps': 0, 'peak_step': (71., 78.)}),
    'animated_userpics': (userpics, {'profile_start': 242, 'sheet_frames': (5, 10),
                                  'peak_change': (0., 20.), 'empty_socket_contrast': (0., 7.),
                                  'socket_shadow': (0., 12.), 'landing_ring': (.80, 1.), 'back_rim_error': (0., 6.),
                                  'story_rail_error': (0., 4.)}),
    'faster_download': (download, {'pdf_top': 527, 'video_top': 702}),
    'quick_replies': (replies, {'suggestions': (180, 181), 'sent': (299, 300), 'received': 343,
                                'scroll_start': 554, 'scroll_end': 591, 'steps': 38, 'lost_steps': 0, 'peak_step': (46., 53.)}),
    'infinite_reactions': (reactions, {'flight_stalls': 0, 'picker_holds': 0, 'scroll_start': (443, 445), 'scroll_end': (477, 479), 'steps': (34, 35),
                            'lost_steps': 0, 'peak_step': (57., 61.)}),
    'emoji_status': (timer, {'hold_frame': 418, 'hold_ms': 585, 'pickup_source': (458, 465), 'native_steps': 14,
                             'moving_steps': 14, 'menu_join': (0., 1.)}),
    'gifts': (gift, {'gift_row_gap': (0, 5), 'gift_row_travel': (0, 9), 'grid_error': (0, 1), 'table_top': (564, 568), 'blue_traces': 0, 'minimum_text_area': (100, 10000), 'footer_ink': 0}),
    'ai_compose': (ai_editor, {'maximum_step': (1, 2), 'preview_gap_px': (24, 600)}),
    'message_privacy': (lambda m, _: {'dialog_exit': first_change(m, 675, 699, 2.65, slice(40, 152))},
                        {'dialog_exit': (679, 683)}),
    'business_bots': (bouquet, {'photo_shift': 0, 'bot_status_gap_px': (14, 400),
                                'header_crossing_px': (500, 32916)}),
    'saved_tags': (lambda m, _: {'entry': opening_crossing(m, True)}, {'entry': (68, 70)}),
    'business_links': (links, {'editor_crossing': (70, 72), 'page_midpoint': (216, 218), 'typing_frames': (35, 39), 'typing_pause': (0, 2),
                                'panel_steps': 13}),
    'more_upload': (upload, {'sticker_steps': 53, 'aligned_holds': 1,
                             'draft_coverage': (.94, 1.), 'draft_checked': 139}),
    'last_seen': (contact, {'chat_start': (694, 695), 'chat_center': (697, 699), 'chat_steps': 12,
                            'max_step': (17, 37)}),
}


def inspect(path, raw, name):
    readout, limits = CHECKS[name]
    require(timeline(path, frames(name, 'iOS')), 'Wrong frame count or nonuniform PTS')
    movie = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        require(movie.isOpened() and (movie.get(3), movie.get(4)) == (780, 1170), 'Wrong video raster')
        actual = readout(movie, raw)
        if name in EDGE_SWEEPS:
            actual.update(history_edges(movie, name))
            limits = dict(limits, header_motion=(5., 255.), input_motion=(7., 255.),
                          below_input_motion=(20., 255.), below_input_detail=(12, 255))
    finally:
        movie.release()
    bad = {}
    for key, wanted in limits.items():
        lo, hi = wanted if isinstance(wanted, tuple) else (wanted, wanted)
        if not lo <= actual[key] <= hi:
            bad[key] = {'expected': wanted, 'got': actual[key]}
    return {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'measured': actual, 'errors': bad}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(os.getenv('IOS_DEMO_ROOT', HERE.parents[2] / '.local/locale14/ios')))
    parser.add_argument('--pack', type=Path, help='Optional premium/ export to inspect instead of native masters')
    parser.add_argument('--lang', nargs='+', choices=list(DIRS), default=list(DIRS))
    parser.add_argument('--scene', nargs='+', choices=list(CHECKS), default=list(CHECKS))
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    rows = {}
    for name in args.scene:
        for code in args.lang:
            key = code + '/iOS/' + name
            folder = args.pack / DIRS[code] / 'iOS' if args.pack else args.root / 'masters' / code
            try:
                row = inspect(folder / (name + '.mp4'), args.root / 'raw' / code / name, name)
            except Exception as exc:
                row = {'errors': {'check': f'{type(exc).__name__}: {exc}'}}
            rows[key] = row
            if row['errors']:
                print(key, row['errors'], flush=True)
        print(name, sum(not rows[code + '/iOS/' + name]['errors'] for code in args.lang), '/', len(args.lang), flush=True)
    out = args.report or args.root / 'checkpoints.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(f'.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + '\n')
    tmp.replace(out)
    return int(any(v['errors'] for v in rows.values()))


if __name__ == '__main__':
    sys.exit(main())

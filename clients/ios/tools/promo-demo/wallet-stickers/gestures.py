#!/usr/bin/env python3
"""Two-finger sticker gestures for the simulator MCP `touch2_path` (points in pt).

A gesture grabs a sticker with two fingers d0 apart centred on it, holds (the sticker gesture claims a touch
after 0.25 s on a grid gift, 0.3 s on a card sticker), then moves the finger midpoint to the target while the
finger distance scales the sticker and their angle turns it. Two fingers also dismiss the gift menu the moment
the gift is claimed, so no menu flashes.

    gestures.py [18pro|duo-outer|duo-inner]   prints one JSON array per gesture of the take
"""
import json, math, sys

D0 = 28.0
def ease(t): return t * t * (3 - 2 * t)

def gesture(start, target, scale=1.0, angle_deg=0.0, hold_ms=300, steps=9, step_ms=45, start_scale=1.0):
    (sx, sy), (tx, ty) = start, target
    pts = []
    def at(mx, my, d, a):
        dx, dy = math.cos(a) * d / 2, math.sin(a) * d / 2
        return {"x1": round(mx - dx, 1), "y1": round(my - dy, 1), "x2": round(mx + dx, 1), "y2": round(my + dy, 1)}
    p = at(sx, sy, D0, 0); p["dt_ms"] = 0; pts.append(p)
    p = at(sx, sy, D0, 0); p["dt_ms"] = hold_ms; pts.append(p)
    a1 = math.radians(angle_deg)
    for i in range(1, steps + 1):
        e = ease(i / steps)
        p = at(sx + (tx - sx) * e, sy + (ty - sy) * e, D0 * (1 + (scale / start_scale - 1) * e), a1 * e)
        p["dt_ms"] = step_ms; pts.append(p)
    p = dict(pts[-1]); p["dt_ms"] = 40; pts.append(p)
    return pts

def waypoints(start, stops, hold_ms=340, step_ms=45):
    """Card-sticker gesture through several (centre, scale, angle_deg, steps) stops."""
    pts = []
    def at(mx, my, d, a):
        dx, dy = math.cos(a) * d / 2, math.sin(a) * d / 2
        return {"x1": round(mx - dx, 1), "y1": round(my - dy, 1), "x2": round(mx + dx, 1), "y2": round(my + dy, 1)}
    cur = (start[0], start[1], 1.0, 0.0)
    p = at(cur[0], cur[1], D0, 0); p["dt_ms"] = 0; pts.append(p)
    p = dict(p); p["dt_ms"] = hold_ms; pts.append(p)
    for (cx, cy), sc, ang, steps in stops:
        for i in range(1, steps + 1):
            e = ease(i / steps)
            x = cur[0] + (cx - cur[0]) * e; y = cur[1] + (cy - cur[1]) * e
            k = cur[2] + (sc - cur[2]) * e; a = cur[3] + (ang - cur[3]) * e
            p = at(x, y, D0 * k, math.radians(a)); p["dt_ms"] = step_ms; pts.append(p)
        cur = (cx, cy, sc, ang)
    p = dict(pts[-1]); p["dt_ms"] = 40; pts.append(p)
    return pts

# Screen geometry per device (pt): the card rect, the six grid tiles (row-major) and the balance diamond.
DEVICES = {
    "18pro":     {"card": (16, 118, 370, 220), "tiles": [(74, 524), (200, 524), (327, 524), (74, 650), (200, 650), (327, 650)], "diamond": (50, 212)},
    "duo-outer": {"card": (16, 66, 350, 208),  "tiles": [(71, 456), (191, 456), (311, 456), (71, 576), (191, 576), (311, 576)], "diamond": (48, 152)},
    # Unfolded, landscape (951×669 pt): the wallet is the right column of the split view.
    "duo-inner": {"card": (491, 70, 360, 214), "tiles": [(548, 468), (670, 468), (794, 468), (548, 591), (670, 591), (794, 591)], "diamond": (524, 158)},
}
DEVICE = DEVICES[sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "18pro"]
CX, CY, CW, CH = DEVICE["card"]
def card_point(rx, ry): return (CX + rx * CW, CY + ry * CH)

PEPE_LANDING = card_point(0.6, 0.677)   # where Apply Color drops a sticker on an empty card (solver aim 0.6 / 0.68)
PEPE = card_point(0.6486, 0.677)        # Pepe's final centre (in the gap between the balance and the chip)

# The composition from Figma (iPhone Duo file, node 27:1870, "Frame 1630557489"): each layer's centre, image
# side and CSS rotation in Figma units. Pepe's 128 maps to the app's maximum sticker scale (1.1); the rest keep
# their size and offset relative to Pepe. Layer order is the placement order (eggs under Pepe, cap on top).
FIGMA_PEPE = ((130.0, 112.0), 128.0)
FIGMA = {
    "egg 89633": ((117.0, 164.0), 32.0, -162.86),
    "egg 63440": ((133.2, 160.2), 32.0, 179.25),
    "eye 62468": ((109.0, 80.0), 32.0, 0.0),
    "eye 1160":  ((139.0, 74.0), 32.0, 119.97),
    "cap":       ((112.5, 47.5), 73.0, 0.0),
}
PEPE_SCALE = 1.1
STICKER_SIDE = CW * 83.4 / 361     # pt of a scale-1 sticker on this card
K = STICKER_SIDE * PEPE_SCALE / FIGMA_PEPE[1]

def figma_target(name):
    (cx, cy), side, rot = FIGMA[name]
    (px, py), _ = FIGMA_PEPE
    return (round(PEPE[0] + (cx - px) * K, 1), round(PEPE[1] + (cy - py) * K, 1)), round(side * K / STICKER_SIDE, 3), rot

def from_grid(tile, name):
    target, scale, rot = figma_target(name)
    return gesture(tile, target, scale=scale, angle_deg=rot)

T = DEVICE["tiles"]
PEPE_ARC = (PEPE_LANDING[0] - 0.0389 * CW, PEPE_LANDING[1] - 0.136 * CH)
TAKE = [
    ("egg 89633",  from_grid(T[1], "egg 89633")),
    ("egg 63440",  from_grid(T[2], "egg 63440")),
    ("pepe",       waypoints(PEPE_LANDING, [(PEPE_ARC, 1.08, -22, 6), (PEPE, PEPE_SCALE, 0, 7)])),
    ("eye 62468",  from_grid(T[3], "eye 62468")),
    ("eye 1160",   from_grid(T[4], "eye 1160")),
    ("cap",        from_grid(T[5], "cap")),
]

# The balance diamond (one finger): touch and flick right at once so it spins fast.
DX, DY = DEVICE["diamond"]
DIAMOND = [{"x": DX, "y": DY, "dt_ms": 0}, {"x": DX, "y": DY, "dt_ms": 40}, {"x": DX + 12, "y": DY, "dt_ms": 16},
           {"x": DX + 45, "y": DY + 1, "dt_ms": 16}, {"x": DX + 90, "y": DY + 2, "dt_ms": 16}, {"x": DX + 135, "y": DY + 2, "dt_ms": 16}]

if __name__ == "__main__":
    for name, pts in TAKE:
        print(name)
        print(json.dumps(pts, separators=(",", ":")))
    for name in FIGMA:
        print("#", name, figma_target(name))
    print("diamond")
    print(json.dumps(DIAMOND, separators=(",", ":")))

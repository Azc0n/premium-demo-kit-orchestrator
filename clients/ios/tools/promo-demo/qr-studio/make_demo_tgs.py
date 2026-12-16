import json, gzip, sys, math
# Vector TGS animations (512x512, 60 fps, 180 frames) for the offline QR demo: a gold star, a gift box, a flame.
OUT = sys.argv[1]

def anim(name, layers):
    return {"tgs": 1, "v": "5.5.2", "fr": 60, "ip": 0, "op": 180, "w": 512, "h": 512, "nm": name, "ddd": 0, "assets": [], "layers": layers}

def tr(p=(0,0), s=(100,100), r=0, o=100, a=(0,0)):
    return {"ty": "tr", "p": {"a":0,"k":list(p)}, "a": {"a":0,"k":list(a)}, "s": {"a":0,"k":list(s)}, "r": {"a":0,"k":r}, "o": {"a":0,"k":o}, "sk": {"a":0,"k":0}, "sa": {"a":0,"k":0}}

def fill(color, o=100):
    return {"ty": "fl", "c": {"a":0,"k":color}, "o": {"a":0,"k":o}, "r": 1}

def keyframes(frames, dims=3):
    ks = []
    for t, v in frames:
        ks.append({"t": t, "s": v, "i": {"x":[0.33]*dims, "y":[1]*dims}, "o": {"x":[0.67]*dims, "y":[0]*dims}})
    return {"a": 1, "k": ks}

def layer(name, shapes, pos=(256,256), scale_frames=None, rot_frames=None, opacity=100):
    ks = {"o": {"a":0,"k":opacity}, "r": {"a":0,"k":0}, "p": {"a":0,"k":[pos[0],pos[1],0]}, "a": {"a":0,"k":[0,0,0]}, "s": {"a":0,"k":[100,100,100]}}
    if scale_frames: ks["s"] = keyframes(scale_frames)
    if rot_frames: ks["r"] = keyframes(rot_frames, 1)
    return {"ddd":0, "ind":1, "ty":4, "nm":name, "sr":1, "ks":ks, "ao":0, "ip":0, "op":180, "st":0, "bm":0, "shapes": shapes}

def path(v, i, o, closed=True):
    return {"ty":"sh", "ks":{"a":0,"k":{"c":closed,"v":v,"i":i,"o":o}}}

def star_path(outer, inner, points=5, cx=0, cy=0):
    v = []
    for k in range(points*2):
        r = outer if k % 2 == 0 else inner
        a = -math.pi/2 + k*math.pi/points
        v.append([round(cx + r*math.cos(a),2), round(cy + r*math.sin(a),2)])
    z = [[0,0]]*len(v)
    return path(v, z, z)

def rect(w, h, x=0, y=0, r=0):
    return {"ty":"rc", "d":1, "s":{"a":0,"k":[w,h]}, "p":{"a":0,"k":[x,y]}, "r":{"a":0,"k":r}}

def ellipse(w, h, x=0, y=0):
    return {"ty":"el", "d":1, "s":{"a":0,"k":[w,h]}, "p":{"a":0,"k":[x,y]}}

def group(name, items):
    return {"ty":"gr", "nm":name, "it": items}

# 1. Gold star: slow rotate-wobble and a twinkle (scale pulse), with a lighter inner star.
star = anim("Star", [
    layer("star", [
        group("outer", [star_path(200, 92), fill([0.98,0.76,0.18,1]), tr()]),
        group("inner", [star_path(130, 60), fill([1.0,0.88,0.42,1]), tr(p=(0,-6))]),
        group("shine", [ellipse(44,44,-50,-40), fill([1,1,1,1], 70), tr()]),
    ], scale_frames=[(0,[100,100,100]),(45,[110,110,100]),(90,[100,100,100]),(135,[110,110,100]),(180,[100,100,100])],
       rot_frames=[(0,[-8]),(90,[8]),(180,[-8])]),
])

# 2. Gift box: red box with a gold ribbon and a bow; the lid bounces.
lid_frames = [(0,[100,100,100]),(30,[100,100,100]),(42,[106,94,100]),(54,[97,104,100]),(66,[100,100,100]),(180,[100,100,100])]
gift = anim("Gift", [
    layer("lid", [
        group("lid", [rect(300, 80, 0, -120, 18), fill([0.86,0.16,0.22,1]), tr()]),
        group("lidRibbon", [rect(56, 80, 0, -120), fill([0.98,0.78,0.22,1]), tr()]),
        group("bowL", [ellipse(110, 70, -70, -185), fill([0.98,0.78,0.22,1]), tr(r=-20)]),
        group("bowR", [ellipse(110, 70, 70, -185), fill([0.98,0.78,0.22,1]), tr(r=20)]),
        group("knot", [ellipse(50, 50, 0, -180), fill([0.9,0.62,0.12,1]), tr()]),
    ], scale_frames=lid_frames),
    layer("box", [
        group("box", [rect(260, 220, 0, 40, 22), fill([0.78,0.12,0.18,1]), tr()]),
        group("ribbon", [rect(56, 220, 0, 40), fill([0.98,0.78,0.22,1]), tr()]),
    ]),
])
gift["layers"][0]["ind"] = 1
gift["layers"][1]["ind"] = 2

# 3. Flame: an outer orange teardrop flickering, a yellow inner flame, a white core.
def teardrop(w, h, cy=0):
    # v: top tip, right, bottom, left
    return path(
        [[0, -h/2 + cy], [w/2, h/6 + cy], [0, h/2 + cy], [-w/2, h/6 + cy]],
        [[w*0.28, -h*0.42], [0, -h*0.22], [w*0.30, 0], [0, h*0.22]],
        [[-w*0.28, -h*0.42], [0, h*0.22], [-w*0.30, 0], [0, -h*0.22]],
    )
def flicker(a, b, period, dims=3, phase=0):
    frames = []
    for t in range(0, 181, period//2):
        s = a if ((t//(period//2)) + phase) % 2 == 0 else b
        frames.append((t, s))
    return frames
flame = anim("Fire", [
    layer("outer", [group("outer", [teardrop(300, 400, 20), fill([0.98,0.45,0.10,1]), tr()])],
          pos=(256,276), scale_frames=flicker([100,100,100],[94,106,100],30), rot_frames=flicker([-4],[4],30,1)),
    layer("mid", [group("mid", [teardrop(200, 270, 70), fill([1.0,0.72,0.16,1]), tr()])],
          pos=(256,296), scale_frames=flicker([100,100,100],[108,94,100],24,phase=1), rot_frames=flicker([5],[-5],24,1)),
    layer("core", [group("core", [teardrop(100, 140, 110), fill([1.0,0.95,0.70,1]), tr()])],
          pos=(256,320), scale_frames=flicker([100,100,100],[90,110,100],18)),
])
for idx, l in enumerate(flame["layers"]):
    l["ind"] = idx + 1

for name, a in [("DemoStarEmoji", star), ("DemoGiftEmoji", gift), ("DemoFireEmoji", flame)]:
    with gzip.open(f"{OUT}/{name}.tgs", "wb") as f:
        f.write(json.dumps(a, separators=(",", ":")).encode())
    print(name)

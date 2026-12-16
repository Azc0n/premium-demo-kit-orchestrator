import json, gzip, sys
# A red heart that beats: one shape layer, 512x512, 60 fps, 180 frames (the format of Telegram's animated emoji).
def ease(t, i=(0.42,1.0), o=(0.58,0.0)):
    return {"t": t, "i": {"x":[i[0]], "y":[i[1]]}, "o": {"x":[o[0]], "y":[o[1]]}}
def kf(frames):  # frames: [(t, value)]
    ks = []
    for idx, (t, v) in enumerate(frames):
        k = {"t": t, "s": v, "i": {"x":[0.3,0.3,0.3], "y":[1,1,1]}, "o": {"x":[0.5,0.5,0.5], "y":[0,0,0]}}
        ks.append(k)
    return {"a": 1, "k": ks}
heart_path = {
    "a": 0,
    "k": {
        "c": True,
        "v": [[0,-70], [-170,0], [0,190], [170,0]],
        "i": [[70,-110], [0,-110], [-110,-70], [0,70]],
        "o": [[-70,-110], [0,70], [110,-70], [0,-110]],
    },
}
def shape_group(color, scale, offset_y=0, opacity=100):
    return {
        "ty": "gr", "nm": "heart",
        "it": [
            {"ty": "sh", "nm": "path", "ks": heart_path},
            {"ty": "fl", "nm": "fill", "c": {"a": 0, "k": color}, "o": {"a": 0, "k": opacity}, "r": 1},
            {"ty": "tr", "p": {"a":0,"k":[0,offset_y]}, "a": {"a":0,"k":[0,0]}, "s": {"a":0,"k":[scale,scale]}, "r": {"a":0,"k":0}, "o": {"a":0,"k":100}, "sk": {"a":0,"k":0}, "sa": {"a":0,"k":0}},
        ],
    }
# beat: two quick pulses then rest, like a heartbeat, over 3 seconds
beat = [(0,[100,100,100]), (12,[114,114,100]), (24,[100,100,100]), (36,[110,110,100]), (50,[100,100,100]), (180,[100,100,100])]
layer = {
    "ddd": 0, "ind": 1, "ty": 4, "nm": "Heart", "sr": 1,
    "ks": {
        "o": {"a":0,"k":100}, "r": {"a":0,"k":0},
        "p": {"a":0,"k":[256,266,0]}, "a": {"a":0,"k":[0,0,0]},
        "s": kf(beat),
    },
    "ao": 0, "ip": 0, "op": 180, "st": 0, "bm": 0,
    "shapes": [
        shape_group([0.9,0.16,0.2,1], 100),              # body
        shape_group([1.0,0.42,0.45,1], 62, -46, 55),     # soft highlight lobe
    ],
}
anim = {"tgs": 1, "v": "5.5.2", "fr": 60, "ip": 0, "op": 180, "w": 512, "h": 512, "nm": "Heart", "ddd": 0, "assets": [], "layers": [layer]}
out = sys.argv[1]
with gzip.open(out, "wb") as f:
    f.write(json.dumps(anim, separators=(",", ":")).encode())
print(out)

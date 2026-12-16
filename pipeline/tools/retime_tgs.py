#!/usr/bin/env python3
"""Retime a TGS (gzipped Lottie) to an exact number of frames at a frame rate by scaling its timeline.

    retime_tgs.py in.tgs out.tgs --frames 210 [--fps 60]

Every time value is multiplied by frames / (op - ip): the composition's ip / op, each layer's ip / op / st and each
keyframe's t (a dict with a numeric "t" inside a "k" list). The result plays for frames / fps seconds on every
platform, whatever frame skipping the player applies (iOS renders custom emoji every second frame: 210 frames at
60 fps = 105 frames of 1/30 s = 3.5 s exactly). Files with time remapping ("tm"), layer stretch ("sr" != 1) or
precomps are refused: check those by eye first.
"""
import argparse
import gzip
import json
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--fps", type=float, default=60.0)
    args = ap.parse_args()
    doc = json.load(gzip.open(args.inp))
    if doc.get("assets"):
        sys.exit("precomps / assets present: not handled")
    span = float(doc["op"]) - float(doc["ip"])
    k = args.frames / span
    counts = {"layers": 0, "keyframes": 0}

    def scale_keyframes(node, parent_key=None):
        if isinstance(node, dict):
            if "tm" in node:
                sys.exit("time remapping present: not handled")
            if node.get("sr", 1) != 1:
                sys.exit("layer stretch present: not handled")
            for key, value in node.items():
                scale_keyframes(value, key)
        elif isinstance(node, list):
            for item in node:
                if parent_key == "k" and isinstance(item, dict) and isinstance(item.get("t"), (int, float)):
                    item["t"] = round(item["t"] * k, 4)
                    counts["keyframes"] += 1
                scale_keyframes(item, parent_key if not isinstance(item, (dict, list)) else None)

    for layer in doc["layers"]:
        for key in ("ip", "op", "st"):
            if key in layer:
                layer[key] = round(layer[key] * k, 4)
        counts["layers"] += 1
    scale_keyframes(doc)
    doc["ip"] = 0 if float(doc["ip"]) == 0 else round(doc["ip"] * k, 4)
    doc["op"] = args.frames if float(doc["ip"]) == 0 else round(doc["op"] * k, 4)
    doc["fr"] = args.fps if args.fps != int(args.fps) else int(args.fps)
    with gzip.GzipFile(args.out, "wb", compresslevel=9, mtime=0) as fh:
        fh.write(json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    print("x%.5f: %d layers, %d keyframes; %s frames at %s fps = %.4f s -> %s" % (
        k, counts["layers"], counts["keyframes"], doc["op"], doc["fr"], (doc["op"] - doc["ip"]) / float(doc["fr"]), args.out))


if __name__ == "__main__":
    main()

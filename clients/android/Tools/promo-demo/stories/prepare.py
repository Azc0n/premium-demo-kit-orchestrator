#!/usr/bin/env python3
"""Prepare media for the stories promo demo.

For every story video referenced by profile.json this writes `<video>.stripped` next to it: the tiny
"stripped" JPEG preview Telegram servers attach to media (what the app shows blurred while a video is
still loading). The bytes are [1, height, width] + JPEG scan data for the fixed header the app keeps in
`org.telegram.messenger.Bitmaps`, so the thumbnail must be encoded with exactly those quantisation and
(standard) Huffman tables - which is why this is done here with Pillow instead of in the app.

Re-run after replacing the placeholder mp4s with the real ones (record.py does it for you).

    Tools/promo-demo/stories/prepare.py [profile.json]

Requires: ffmpeg on PATH, Pillow (`pip install pillow`).
"""
import io
import json
import os
import re
import subprocess
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow is required: pip install pillow (or use python3)")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BITMAPS_JAVA = os.path.join(ROOT, "TMessagesProj/src/main/java/org/telegram/messenger/Bitmaps.java")
THUMB_WIDTH = 40  # what the servers use for stripped previews


def load_header():
    src = open(BITMAPS_JAVA, encoding="utf-8").read()
    m = re.search(r"header = new byte\[\]\{(.*?)\};", src, re.S)
    return bytes(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", m.group(1)))


def parse_qtables(header):
    tables = {}
    i = 2
    while i < len(header):
        marker, length = header[i + 1], int.from_bytes(header[i + 2:i + 4], "big")
        seg = header[i + 4:i + 2 + length]
        if marker == 0xDB:
            j = 0
            while j < len(seg):
                tq = seg[j] & 15
                tables[tq] = list(seg[j + 1:j + 65])
                j += 65
        if marker == 0xDA:
            break
        i += 2 + length
    return [tables[0], tables[1]]


def first_frame(video):
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", video, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
        check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(out)).convert("RGB")


def stripped_bytes(img, qtables):
    w = THUMB_WIDTH
    h = max(1, min(255, round(img.height * w / img.width)))
    small = img.resize((w, h), Image.LANCZOS)
    buf = io.BytesIO()
    # libjpeg standard Huffman tables are used when optimize=False; qtables/subsampling match Bitmaps.header
    small.save(buf, "JPEG", qtables=qtables, subsampling="4:2:0", optimize=False)
    data = buf.getvalue()
    sos = data.find(b"\xff\xda")
    assert sos > 0, "no SOS marker"
    sos_len = int.from_bytes(data[sos + 2:sos + 4], "big")
    scan = data[sos + 2 + sos_len:]
    if scan.endswith(b"\xff\xd9"):
        scan = scan[:-2]
    return bytes([1, h, w]) + scan, (w, h)


def verify(stripped, header):
    """Decode the way the app does (header + scan + footer, patched dimensions)."""
    data = bytearray(header) + stripped[3:] + b"\xff\xd9"
    data[164] = stripped[1]
    data[166] = stripped[2]
    img = Image.open(io.BytesIO(bytes(data)))
    img.load()
    return img.size


def main():
    profile_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "profile.json")
    base = os.path.dirname(os.path.abspath(profile_path))
    profile = json.load(open(profile_path, encoding="utf-8"))
    header = load_header()
    qtables = parse_qtables(header)
    peers = profile.get("contacts", []) + profile.get("groups", []) + profile.get("channels", [])
    done = 0
    for peer in peers:
        for story in peer.get("stories", []):
            path = story.get("path")
            if not path:
                continue
            video = os.path.join(base, path)
            if not os.path.exists(video):
                print(f"missing: {video}")
                continue
            data, size = stripped_bytes(first_frame(video), qtables)
            decoded = verify(data, header)
            assert decoded == size, (decoded, size)
            with open(video + ".stripped", "wb") as f:
                f.write(data)
            print(f"{path}: stripped {size[0]}x{size[1]} ({len(data)} bytes)")
            done += 1
    print(f"{done} stripped thumbnail(s) written")


if __name__ == "__main__":
    main()

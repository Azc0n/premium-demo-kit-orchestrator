#!/usr/bin/env python3
"""Build a `--demo-qr-assets` folder for the offline QR generator demo from public Telegram links.

    fetch_assets.py <out dir> [--max N] https://t.me/nft/PlushPepe-831 [https://t.me/nft/...] [https://t.me/addemoji/SetName ...]

- t.me/nft/<slug>: the public gift page gives the model TGS, the four backdrop colours, the names, the number
  and the issued/total count. The symbol (pattern) is only there as a 128x128 WebP, so it is vectorised
  (alpha mask -> marching squares -> Lottie shape layer) into a TGS the app can tint.
- t.me/addemoji/<name> (or addstickers): the page has no files; the set is read through the Bot API, so
  `BOT_TOKEN` must be in the environment (any bot from @BotFather). Animated (TGS) emoji only.

Writes `<out dir>/qr-studio.json` plus the TGS files; the folder is passed to relaunch.sh --qr-assets.
Sections that get no data are left out of the JSON, so the built-in demo data stays for them.
"""
import gzip, html, json, os, re, struct, subprocess, sys, tempfile, urllib.request, zlib

UA = {"User-Agent": "Mozilla/5.0"}

def fetch(url, binary=False, attempts=4):
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return data if binary else data.decode("utf-8", "ignore")
        except Exception as error:                                   # handshake timeouts and 429s are routine on long runs
            if attempt == attempts - 1: raise
            import time; time.sleep(2 * (attempt + 1))

# ---------- PNG (RGBA 8-bit, as sips writes it) ----------
def read_png_alpha(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, chunks, w = 8, [], 0
    while pos < len(data):
        n, = struct.unpack(">I", data[pos:pos+4]); t = data[pos+4:pos+8]; body = data[pos+8:pos+8+n]; pos += 12 + n
        if t == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10]); assert depth == 8 and ctype in (6, 2), "need 8-bit RGB(A) PNG"
            bpp = 4 if ctype == 6 else 3
        elif t == b"IDAT": chunks.append(body)
    raw = zlib.decompress(b"".join(chunks)); stride = w * bpp; out = []; prev = bytearray(stride); i = 0
    for y in range(h):
        f = raw[i]; line = bytearray(raw[i+1:i+1+stride]); i += 1 + stride
        for x in range(stride):
            a = line[x-bpp] if x >= bpp else 0; b = prev[x]; c = prev[x-bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out.append([line[x*bpp+3] if bpp == 4 else 255 for x in range(w)]); prev = line
    return w, h, out

# ---------- marching squares on the alpha mask ----------
def trace_mask(w, h, alpha, threshold=96):
    inside = lambda x, y: 0 <= x < w and 0 <= y < h and alpha[y][x] >= threshold
    # Collect boundary edges of filled pixels (as directed segments, clockwise around filled area).
    edges = {}
    for y in range(h):
        for x in range(w):
            if not inside(x, y): continue
            if not inside(x, y-1): edges[(x, y)] = (x+1, y)        # top edge, left->right
            if not inside(x+1, y): edges[(x+1, y)] = (x+1, y+1)    # right edge, top->bottom
            if not inside(x, y+1): edges[(x+1, y+1)] = (x, y+1)    # bottom edge, right->left
            if not inside(x-1, y): edges[(x, y+1)] = (x, y)        # left edge, bottom->top
    # Chain segments into closed loops. Ambiguous corners (two outgoing edges) are rare here; take any.
    outgoing = {}
    for a, b in edges.items(): outgoing.setdefault(a, []).append(b)
    loops, used = [], set()
    for start in list(edges.keys()):
        if start in used: continue
        loop, cur = [], start
        while True:
            used.add(cur); loop.append(cur)
            nxts = [n for n in outgoing.get(cur, []) if n not in used or n == start]
            if not nxts: break
            cur = nxts[0]
            if cur == start: break
        if len(loop) >= 4: loops.append(loop)
    return loops

def simplify(points, eps=0.6):
    # Ramer-Douglas-Peucker on a closed loop.
    def rdp(pts):
        if len(pts) < 3: return pts
        (x1, y1), (x2, y2) = pts[0], pts[-1]; dx, dy = x2-x1, y2-y1; L = (dx*dx+dy*dy) ** 0.5 or 1e-9
        dmax, idx = 0, 0
        for i in range(1, len(pts)-1):
            d = abs(dy*pts[i][0] - dx*pts[i][1] + x2*y1 - y2*x1) / L
            if d > dmax: dmax, idx = d, i
        if dmax > eps: return rdp(pts[:idx+1])[:-1] + rdp(pts[idx:])
        return [pts[0], pts[-1]]
    half = len(points) // 2
    a = rdp(points[:half+1]); b = rdp(points[half:] + [points[0]])
    return a[:-1] + b[:-1]

def mask_to_tgs(png_path, out_path, name):
    w, h, alpha = read_png_alpha(png_path)
    loops = trace_mask(w, h, alpha)
    scale = 512.0 / max(w, h); ox = (512 - w*scale) / 2; oy = (512 - h*scale) / 2
    shapes = []
    for loop in loops:
        pts = simplify(loop)
        if len(pts) < 3: continue
        v = [[round(x*scale + ox, 1), round(y*scale + oy, 1)] for x, y in pts]
        z = [[0, 0]] * len(v)
        shapes.append({"ty": "sh", "ks": {"a": 0, "k": {"c": True, "v": v, "i": z, "o": z}}})
    group = {"ty": "gr", "nm": name, "it": shapes + [
        {"ty": "fl", "c": {"a": 0, "k": [1, 1, 1, 1]}, "o": {"a": 0, "k": 100}, "r": 2},   # even-odd: holes stay holes
        {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}, "sk": {"a": 0, "k": 0}, "sa": {"a": 0, "k": 0}}]}
    layer = {"ddd": 0, "ind": 1, "ty": 4, "nm": name, "sr": 1, "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [0, 0, 0]}, "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}}, "ao": 0, "ip": 0, "op": 180, "st": 0, "bm": 0, "shapes": [group]}
    anim = {"tgs": 1, "v": "5.5.2", "fr": 60, "ip": 0, "op": 180, "w": 512, "h": 512, "nm": name, "ddd": 0, "assets": [], "layers": [layer]}
    with gzip.open(out_path, "wb") as f: f.write(json.dumps(anim, separators=(",", ":")).encode())
    return len(shapes)

# ---------- t.me/nft/<slug> ----------
def gift_from_page(slug, out_dir):
    page = fetch(f"https://t.me/nft/{slug}")
    def meta(prop):
        m = re.search(r'<meta (?:property|name)="%s" content="([^"]*)"' % re.escape(prop), page); return html.unescape(m.group(1)) if m else ""
    title_full = meta("twitter:title") or meta("og:title")          # "Plush Pepe #831"
    m = re.match(r"(.*?)\s*#(\d+)\s*$", title_full); title, number = (m.group(1), int(m.group(2))) if m else (title_full, 0)
    desc = meta("og:description")                                   # "Model: X-Ray Backdrop: Electric Purple Symbol: Celtic Cross"
    names = dict(re.findall(r"(Model|Backdrop|Symbol):\s*(.*?)\s*(?=Model:|Backdrop:|Symbol:|$)", desc))
    stops = re.findall(r'stop-color="(#[0-9a-fA-F]{6})"', page)
    flood = re.search(r'flood-color="(#[0-9a-fA-F]{6})"', page)
    textc = re.search(r'tgme_gift_number_label" style="color: (#[0-9a-fA-F]{6})', page)
    issued = re.search(r"([\d\s ]+)/([\d\s ]+) issued", html.unescape(re.sub(r"<[^>]+>", " ", page)))
    num = lambda s: int(re.sub(r"\D", "", s))
    model_url = re.search(r'srcset="(https://[^"]+sticker\.tgs[^"]*)"', page)
    pattern_url = re.search(r'<image id="giftPattern"[^>]*xlink:href="([^"]+)"', page)
    if not model_url: raise SystemExit(f"{slug}: no model TGS on the page")
    model_file = f"{slug}-model.tgs"; open(os.path.join(out_dir, model_file), "wb").write(fetch(html.unescape(model_url.group(1)), binary=True))
    pattern_file = None
    if pattern_url:
        webp = os.path.join(out_dir, f"{slug}-symbol.webp"); open(webp, "wb").write(fetch(html.unescape(pattern_url.group(1)), binary=True))
        png = os.path.join(out_dir, f"{slug}-symbol.png")
        subprocess.run(["sips", "-s", "format", "png", webp, "--out", png], check=True, capture_output=True)
        pattern_file = f"{slug}-pattern.tgs"; n = mask_to_tgs(png, os.path.join(out_dir, pattern_file), names.get("Symbol", "Symbol"))
        os.remove(webp); os.remove(png); print(f"  symbol vectorised: {n} contours")
    gift = {"title": title, "number": number, "slug": slug,
            "issued": num(issued.group(1)) if issued else 1000, "total": num(issued.group(2)) if issued else 5000,
            "model": {"name": names.get("Model", "Model"), "file": model_file},
            "pattern": {"name": names.get("Symbol", "Symbol"), "file": pattern_file or model_file},
            "backdrop": {"name": names.get("Backdrop", "Backdrop"),
                         "center": stops[0] if stops else "#363738", "edge": stops[1] if len(stops) > 1 else "#0e0f0f",
                         "pattern": flood.group(1) if flood else "#6c6868", "text": textc.group(1) if textc else "#8c8f91"}}
    print(f"  {title} #{number}: model {names.get('Model')}, backdrop {names.get('Backdrop')} {gift['backdrop']}, symbol {names.get('Symbol')}")
    return gift

# ---------- t.me/addemoji/<name> via Bot API ----------
def emoji_set_from_bot_api(name, out_dir):
    token = os.environ.get("BOT_TOKEN")
    if not token:
        print(f"  {name}: skipped, set BOT_TOKEN (a bot from @BotFather) to download emoji sets"); return None
    api = f"https://api.telegram.org/bot{token}"
    info = json.loads(fetch(f"{api}/getStickerSet?name={name}"))
    if not info.get("ok"): raise SystemExit(f"{name}: {info}")
    result = info["result"]
    stickers = [(i, st) for i, st in enumerate(result["stickers"]) if st.get("is_animated")]   # TGS only: the screen drops static/video emoji
    if MAX_EMOJI: stickers = stickers[:MAX_EMOJI]
    def download(entry):
        i, st = entry
        file_name = f"{name}-{i:03d}.tgs"
        path = os.path.join(out_dir, file_name)
        if not os.path.exists(path):
            f = json.loads(fetch(f"{api}/getFile?file_id={st['file_id']}"))["result"]
            open(path, "wb").write(fetch(f"https://api.telegram.org/file/bot{token}/{f['file_path']}", binary=True))
        return {"emoji": st.get("emoji", "⭐"), "name": result["title"], "file": file_name}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=8) as pool:
        items = list(pool.map(download, stickers))
    print(f"  {result['title']}: {len(items)} animated emoji" + (f" (of {len(result['stickers'])}, --max)" if MAX_EMOJI else ""))
    return {"title": result["title"], "shortName": name, "emoji": items}

MAX_EMOJI = 0

def main():
    global MAX_EMOJI
    args = sys.argv[1:]
    if "--max" in args:                                              # --max N: only the first N emoji of each set
        i = args.index("--max"); MAX_EMOJI = int(args[i + 1]); del args[i:i + 2]
    if len(args) < 2: raise SystemExit(__doc__)
    out_dir = args[0]; os.makedirs(out_dir, exist_ok=True)
    gifts, packs = [], []
    for link in args[1:]:
        m = re.search(r"t\.me/nft/([\w-]+)", link)
        if m: print(link); gifts.append(gift_from_page(m.group(1), out_dir)); continue
        m = re.search(r"t\.me/(?:addemoji|addstickers)/(\w+)", link)
        if m:
            print(link); pack = emoji_set_from_bot_api(m.group(1), out_dir)
            if pack: packs.append(pack)
            continue
        print(f"skipping unknown link {link}")
    manifest = {}
    if gifts: manifest["gifts"] = gifts
    if packs:
        manifest["packs"] = packs
        seen, emoji = set(), []
        for p in packs:
            for e in p["emoji"]:
                if e["emoji"] not in seen: seen.add(e["emoji"]); emoji.append(e)
        manifest["emoji"] = emoji                                    # the same files double as the Unicode emoji offered
    json.dump(manifest, open(os.path.join(out_dir, "qr-studio.json"), "w"), ensure_ascii=False, indent=2)
    print(f"wrote {out_dir}/qr-studio.json")

if __name__ == "__main__":
    main()

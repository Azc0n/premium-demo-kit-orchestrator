#!/usr/bin/env python3
"""Download & verify official Telegram iOS (.strings) and Android (.xml) language packs for all 20 target languages."""
import concurrent.futures, json, os, re, sys, urllib.request

ROOT = "@PROJECT@"
PACK_DIR = os.path.join(ROOT, "pipeline/assets/language-packs")
LANG_JSON = os.path.join(PACK_DIR, "languages.json")

os.makedirs(os.path.join(PACK_DIR, "ios"), exist_ok=True)
os.makedirs(os.path.join(PACK_DIR, "android"), exist_ok=True)

# Known 13.2 iOS English key patches (like business_links \u{2060} bug)
IOS_PATCHES = {
    "en": {
        # Fix raw \u{2060} literal in 13.2 BusinessLinks_Footer
        "\\u{2060}": "",
    }
}

def fetch_one(lang):
    code = lang["code"]
    slug = lang["tgSlug"]
    results = {}
    for plat, ext in [("ios", "strings"), ("android", "xml")]:
        dst = os.path.join(PACK_DIR, plat, f"{code}.{ext}")
        url = f"https://translations.telegram.org/{slug}/{plat}/export"
        req = urllib.request.Request(url, headers={"User-Agent": "TelegramPromoPipeline/2.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        text = data.decode("utf-8", errors="replace")
        # Patch known broken 13.2 escape sequences like raw \u{2060}
        if plat == "ios":
            text = text.replace("\\u{2060}", "")
            # Validate .strings key count
            keys = re.findall(r'^"([^"]+)"\s*=', text, re.M)
            n_keys = len(keys)
        else:
            keys = re.findall(r'<string\s+name="([^"]+)"', text)
            n_keys = len(keys)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(text)
        results[plat] = (len(data), n_keys)
    return code, results

def main():
    meta = json.load(open(LANG_JSON, encoding="utf-8"))
    langs = meta["languages"]
    print(f"Downloading official Telegram language packs for {len(langs)} languages (en + top 20)...")
    ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_one, l) for l in langs]
        for f in concurrent.futures.as_completed(futs):
            try:
                code, res = f.result()
                ib, ik = res["ios"]
                ab, ak = res["android"]
                print(f"  [OK] {code:8s}  iOS: {ik:5d} keys ({ib//1024:4d} KB) | Android: {ak:5d} keys ({ab//1024:4d} KB)")
                ok += 1
            except Exception as e:
                print(f"  [ERR] {e}")
    print(f"Done: {ok}/{len(langs)} languages downloaded into {PACK_DIR}")
    return 0 if ok == len(langs) else 1

if __name__ == "__main__":
    sys.exit(main())

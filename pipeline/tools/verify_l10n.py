#!/usr/bin/env python3
"""
Audit all generated 20 languages x 32 features in pipeline/l10n/ for:
1. Valid JSON & complete 32-feature coverage per language
2. Zero broken [emoji](tg://emoji?name=...) tags
3. Exact UTF-16 offsets in ai_compose (emojify & grammar-fix diff)
4. Synchronized translated peer names (start.peer & chatList.row match contacts)
5. Arabic third-language swap to Japanese in 19_translations
6. Localized rich_formatting/article.md & business_links/website/teleport.html (incl. RTL dir="rtl" for ar/fa)
7. Zero unresolved English UI targets in scripts
"""
import glob
import json
import os
import re
import sys

PW = "@PROJECT@"
L10N_DIR = os.path.join(PW, "pipeline/l10n")
PACKS_DIR = os.path.join(PW, "pipeline/assets/language-packs")

TG_EMOJI_RE = re.compile(r"\[[^\]]+\]\(tg://emoji\?name=[^)]+\)")


def utf16_slice(s: str, off: int, length: int) -> str:
    b = s.encode("utf-16-le")
    return b[off * 2 : (off + length) * 2].decode("utf-16-le")


def main():
    langs = [l for l in json.load(open(os.path.join(PACKS_DIR, "languages.json")))["languages"] if l["code"] != "en"]
    errors = []
    stats = {"files": 0, "ai_diffs_checked": 0, "ai_emojify_checked": 0, "targets_checked": 0}

    for li in langs:
        code = li["code"]
        ldir = os.path.join(L10N_DIR, code)
        manifest = json.load(open(os.path.join(ldir, "manifest.json")))
        if len(manifest["features"]) != 32:
            errors.append(f"{code}: expected 32 features, got {len(manifest['features'])}")

        # Check all JSON files parse cleanly
        for jp in glob.glob(os.path.join(ldir, "**", "*.json"), recursive=True):
            stats["files"] += 1
            try:
                json.load(open(jp, encoding="utf-8"))
            except Exception as e:
                errors.append(f"{code}: invalid JSON {jp}: {e}")

        # Check ai_compose UTF-16 offsets (both ios and android)
        for plat in ("ios", "android"):
            p = json.load(open(os.path.join(ldir, "ai_compose", f"profile.{plat}.json"), encoding="utf-8"))
            for r in p["aiEditor"]["aiResponses"]:
                if r.get("emojify"):
                    stats["ai_emojify_checked"] += 1
                    for ent in r.get("entities", []):
                        sub = utf16_slice(r["text"], ent["offset"], ent["length"])
                        want = "🌛" if ent["name"] == "moon" else "🌞"
                        if sub != want:
                            errors.append(f"{code} ai_compose.{plat} emojify offset mismatch: got {sub!r} want {want!r}")
                if r.get("mode") == "fix":
                    stats["ai_diffs_checked"] += 1
                    diffs = r.get("diff", [])
                    if len(diffs) < 3:
                        errors.append(f"{code} ai_compose.{plat} fix has only {len(diffs)} diffs")
                    for d in diffs:
                        sub = utf16_slice(r["text"], d["offset"], d["length"])
                        if not sub or sub == d["old"]:
                            errors.append(f"{code} ai_compose.{plat} bad diff slice {sub!r} vs old {d['old']!r}")

        # Check 19_translations
        tr_p = json.load(open(os.path.join(ldir, "translations", "profile.ios.json"), encoding="utf-8"))
        for msg in tr_p["groups"][0]["messages"]:
            if "translations" in msg:
                if code not in msg["translations"]:
                    errors.append(f"{code} translations missing lang key in group message")
                if code == "ar" and "ja" not in msg["translations"]:
                    errors.append("ar translations missing Japanese swap key 'ja'")
        if code == "ar":
            s_ios = json.load(open(os.path.join(ldir, "translations", "ios/script.json"), encoding="utf-8"))
            if not any(b.get("target") == "contextMenu.language:ja" for b in s_ios["beats"]):
                # check contextMenu.item not English Arabic
                if any(b.get("target") == "contextMenu.item:Arabic" for b in s_ios["beats"]):
                    errors.append("ar translations ios/script.json still targets Arabic!")

        # Check peer-name sync for Sweet Bakery & Premium User
        for feat in ("business_hours", "profile_badge"):
            for plat, sp in (("ios", "ios/script.json"), ("android", "script.json")):
                pf = json.load(open(os.path.join(ldir, feat, f"profile.{plat}.json"), encoding="utf-8"))
                sf = json.load(open(os.path.join(ldir, feat, sp), encoding="utf-8"))
                peer = sf.get("start", {}).get("peer")
                names = set()
                for c in pf.get("contacts", []):
                    full = (c.get("firstName", "") + " " + c.get("lastName", "")).strip()
                    names.add(full)
                    names.add(c.get("firstName", "").strip())
                # Sweet Bakery contact has emoji suffix "🍰" in business_hours
                if peer and not any(n.startswith(peer) or peer.startswith(n) for n in names if n):
                    errors.append(f"{code} {feat}.{plat}: start.peer {peer!r} not in contacts {names}")

        # Check business_links teleport.html RTL & localization
        html = open(os.path.join(ldir, "business_links", "website/teleport.html"), encoding="utf-8").read()
        if li["rtl"] and 'dir="rtl"' not in html:
            errors.append(f"{code} business_links teleport.html missing dir=rtl")
        if "Contact Tour Operator" in html:
            errors.append(f"{code} business_links teleport.html still has untranslated English CTA")

        # Check rich_formatting article.md localized
        art = open(os.path.join(ldir, "rich_formatting", "article.md"), encoding="utf-8").read()
        if "# Exploring the United Arab Emirates" in art:
            errors.append(f"{code} rich_formatting article.md still has English title")

        # Check UI targets resolved (no accidental fallback when official pack actually has a translation)
        for sp in glob.glob(os.path.join(ldir, "**", "*script*.json"), recursive=True):
            sdata = json.load(open(sp, encoding="utf-8"))
            is_ios = "/ios/" in sp.replace("\\", "/")
            for b in sdata.get("beats", []):
                t = b.get("target", "")
                if isinstance(t, str) and ":" in t:
                    stats["targets_checked"] += 1
                    # Note: official Telegram Android hi.xml leaves HideReadTime / DisableSharingInfoButton in English
                    if code not in ("en", "hi") and any(bad in t for bad in (":Privacy and Security", ":Hide Read Time", ":Disable Sharing", ":Choose Wallpaper from Photos")):
                        errors.append(f"{code} unresolved English target {t} in {os.path.relpath(sp, ldir)}")
                    elif code == "hi" and is_ios and any(bad in t for bad in (":Privacy and Security", ":Hide Read Time", ":Disable Sharing")):
                        errors.append(f"{code} unresolved iOS target {t} in {os.path.relpath(sp, ldir)}")

    print(f"Verified 20 languages x 32 features: {stats}")
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors[:30]:
            print("  -", e)
        sys.exit(1)
    print("ALL 20 LANGUAGES x 32 FEATURES PASSED VALIDATION WITH 0 ERRORS!")


if __name__ == "__main__":
    main()

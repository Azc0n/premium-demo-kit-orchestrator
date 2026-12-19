#!/usr/bin/env python3
"""
Generate complete, ready-to-record localized clip bundles for all 32 Telegram Premium Paywall
features across all 20 top Telegram languages under pipeline/l10n/<lang>/<feature>/.

Features:
- Uses official Telegram iOS (.strings) and Android (.xml) language packs from
  pipeline/assets/language-packs/{ios,android}/ to resolve UI targets in scripts.
- Uses curated, G11-compliant content translations from
  pipeline/assets/language-packs/translations/<lang>.json.
- Automatically synchronizes translated peer names ("Sweet Bakery", "Premium User") and
  ai_compose style buttons across profiles and scripts.
- Recomputes UTF-16 entity offsets for ai_compose emojify (🌛, 🌞) and grammar-fix diff waves.
- Handles 19_translations Arabic third-language swap to Japanese (decision 30.10).
- Localizes rich_formatting/article.md and business_links/website/teleport.html (with RTL support).

Usage:
  python3 pipeline/tools/generate_l10n.py --all
  python3 pipeline/tools/generate_l10n.py --lang ru ar hi --feature business_hours profile_badge
"""
import argparse
import copy
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

PW = "@PROJECT@"
PACKS_DIR = os.path.join(PW, "pipeline/assets/language-packs")
CLIPS_DIR = os.path.join(PW, "pipeline/clips")
OUT_ROOT = os.path.join(PW, "pipeline/l10n")

ACTIVE_FEATURES = [
    "folder_tags", "business_hours", "business_location", "away_message", "greeting_message",
    "profile_badge", "advanced_chat_management", "business_intro", "business_links", "business_bots",
    "quick_replies", "todo", "voice_to_text", "ai_compose", "animated_emoji", "effects",
    "faster_download", "more_upload", "translations", "message_privacy", "saved_tags",
    "pm_noforwards", "no_ads", "last_seen", "rich_formatting", "wallpapers",
    "infinite_reactions", "peer_colors", "emoji_status", "gifts", "animated_userpics", "message_privacy_legacy",
]


def utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def utf16_offset(full: str, py_index: int) -> int:
    return utf16_len(full[:py_index])


def parse_ios_strings(path: str) -> dict:
    txt = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'^"([^"]+)"\s*=\s*"((?:[^"\\]|\\.)*)";', txt, re.M):
        val = m.group(2).replace('\\n', '\n').replace('\\"', '"').replace('\\\\', '\\')
        out[m.group(1)] = val
    return out


def parse_android_xml(path: str) -> dict:
    out = {}
    root = ET.parse(path).getroot()
    for el in root.findall("string"):
        if el.text is not None:
            val = el.text.replace("\\n", "\n").replace("\\'", "'").replace('\\"', '"')
            out[el.attrib["name"]] = val
    return out


def resolve_ui_label(label: str, platform: str, ui_map: dict, pack: dict) -> str:
    spec = ui_map.get(label, {}).get(platform)
    if not spec:
        return label
    raw = None
    if "key" in spec:
        raw = pack.get(spec["key"])
    elif "keys" in spec:
        for k in spec["keys"]:
            if k in pack:
                raw = pack[k]
                break
    if not raw:
        return label
    if spec.get("fmt") is not None:
        fmt = spec["fmt"]
        raw = re.sub(r"%(\d+\$)?[@ds]", fmt, raw)
    if spec.get("stripPlaceholder"):
        raw = re.sub(r"\s*%(\d+\$)?[@ds].*$", "", raw).strip()
    return raw


def translate_profile_obj(obj, tr: dict, feat: str, lang: str, peer_renames: dict, key_path: str = ""):
    if isinstance(obj, dict):
        # Special: 19_translations message dict with "translations"
        if feat == "translations" and "translations" in obj and isinstance(obj["translations"], dict):
            new_d = copy.deepcopy(obj)
            en_tr = obj["translations"].get("en")
            if isinstance(en_tr, str) and en_tr in tr:
                new_d["translations"][lang] = tr[en_tr]
            # For Arabic UI, third language becomes Japanese (decision 30.10)
            if lang == "ar" and isinstance(en_tr, str):
                ja_map = tr.get("__translations_ja__") or {}
                if en_tr in ja_map:
                    new_d["translations"]["ja"] = ja_map[en_tr]
            return new_d

        new_d = {}
        for k, v in obj.items():
            if k.startswith("_"):
                continue
            # Special: saved_tags tagTitles
            if k == "tagTitles" and isinstance(v, dict):
                new_d[k] = {tk: tr.get(tv, tv) for tk, tv in v.items()}
                continue
            # Special: G11 translated peer names (Sweet Bakery, Premium User)
            if k == "firstName" and isinstance(v, str):
                full_en = (v + " " + obj.get("lastName", "")).strip()
                if full_en in peer_renames:
                    renamed = peer_renames[full_en]
                    if obj.get("lastName"):
                        parts = renamed.split(" ", 1)
                        new_d["firstName"] = parts[0]
                        new_d["lastName"] = parts[1] if len(parts) > 1 else ""
                    else:
                        new_d["firstName"] = renamed
                    continue
            if k == "lastName" and isinstance(obj.get("firstName"), str):
                full_en = (obj["firstName"] + " " + str(v)).strip()
                if full_en in peer_renames:
                    continue  # already handled with firstName
            # Translate peer references in dialogOrder / folders.chats / resolve.peer
            if k == "peer" and isinstance(v, str) and v in peer_renames:
                new_d[k] = peer_renames[v]
                continue
            if k in ("dialogOrder", "chats") and isinstance(v, list):
                new_d[k] = [peer_renames.get(x, x) if isinstance(x, str) else x for x in v]
                continue
            # For translations feature, keep original foreign group/channel text untouched
            if feat == "translations" and k in ("text", "title") and key_path.startswith((".channels", ".groups")):
                new_d[k] = v
                continue
            new_d[k] = translate_profile_obj(v, tr, feat, lang, peer_renames, f"{key_path}.{k}")
        return new_d

    if isinstance(obj, list):
        return [translate_profile_obj(x, tr, feat, lang, peer_renames, f"{key_path}[]") for x in obj]

    if isinstance(obj, str):
        return tr.get(obj, obj)

    return obj


def fix_ai_compose_profile(profile: dict, tr: dict):
    ai = profile.get("aiEditor")
    if not isinstance(ai, dict):
        return
    resps = ai.get("aiResponses")
    if not isinstance(resps, list):
        return
    for r in resps:
        if not isinstance(r, dict):
            continue
        # Recompute UTF-16 offsets for emojify (🌛, 🌞)
        if r.get("emojify") is True and isinstance(r.get("entities"), list) and isinstance(r.get("text"), str):
            txt = r["text"]
            new_ents = []
            for ent in r["entities"]:
                em = "🌛" if ent.get("name") == "moon" else ("🌞" if ent.get("name") == "sun" else None)
                if em and em in txt:
                    idx = txt.index(em)
                    e2 = dict(ent)
                    e2["offset"] = utf16_offset(txt, idx)
                    e2["length"] = utf16_len(em)
                    new_ents.append(e2)
            r["entities"] = new_ents

        # Recompute UTF-16 diff offsets for mode=="fix"
        if r.get("mode") == "fix" and isinstance(r.get("text"), str):
            pairs = tr.get("__ai_fix_pairs__") or []
            txt = r["text"]
            diffs = []
            cursor = 0
            for wrong, right in pairs:
                pos = txt.find(right, cursor)
                if pos < 0:
                    pos = txt.find(right)
                if pos >= 0:
                    diffs.append({
                        "type": "replace",
                        "offset": utf16_offset(txt, pos),
                        "length": utf16_len(right),
                        "old": wrong,
                    })
                    cursor = pos + len(right)
            if diffs:
                r["diff"] = diffs
                if isinstance(r.get("steps"), dict):
                    n = len(diffs)
                    # Space steps smoothly across 180..1250 ms matching EN rhythm
                    r["steps"]["timesMs"] = [
                        int(round(183 + (1250 - 183) * (i / max(1, n - 1)))) for i in range(n)
                    ]


def localize_target(val: str, platform: str, lang: str, ui_map: dict, pack: dict, tr: dict, peer_renames: dict, feat: str) -> str:
    if not isinstance(val, str) or ":" not in val:
        return val
    # Leave already-keyed Android @ResourceKey / iOS Dot.Key targets alone (the apps resolve them natively!)
    prefix, rest = val.split(":", 1)
    if rest.startswith("@"):
        return val

    # Special: 19_translations Arabic UI switches 3rd target language from Arabic -> Japanese
    if feat == "translations" and lang == "ar":
        if val == "contextMenu.item:Arabic":
            return f"contextMenu.item:{resolve_ui_label('Japanese', platform, ui_map, pack)}"
        if val == "contextMenu.language:ar":
            return "contextMenu.language:ja"

    # Peer-name rows (chatList.row:Sweet Bakery, chatList.row:Premium User)
    if prefix in ("chatList.row", "profile", "chat.avatar") and rest in peer_renames:
        return f"{prefix}:{peer_renames[rest]}"

    # Suffix-preserved targets like settings.row:Hide Read Time.switch or Android Premium star rows ("Messages \u2009★")
    suffix = ""
    base = rest
    for sfx in (".switch", ".avatar", ".chevron", ".thumbnail", " \u2009★"):
        if base.endswith(sfx):
            base = base[:-len(sfx)]
            suffix = sfx
            break

    # Chat message substring match targets
    if prefix == "chat.message":
        # e.g. chat.message:Need our lecture notes?
        if base in tr:
            return f"{prefix}:{tr[base]}{suffix}"
        # prefix matches like "Guys.reactionButton:..." or "Check this site"
        for en_s, loc_s in tr.items():
            if isinstance(loc_s, str) and en_s.startswith(base) and len(base) >= 6 and "." not in base:
                # The iOS reaction snapshot looks up the literal message
                # prefix, including line breaks inside its first three words.
                if platform == "ios" and feat == "infinite_reactions":
                    match = re.match(r"\s*\S+(?:\s+\S+){0,2}", loc_s)
                    if match:
                        return f"{prefix}:{match.group(0)}{suffix}"
                words = loc_s.split()
                return f"{prefix}:{' '.join(words[:3])}{suffix}"
        return val

    # ai_compose custom style chips (Biblical, Short)
    if feat == "ai_compose" and prefix == "sheet.button" and base in ("Biblical", "Short", "Formal", "Tribal", "Zen", "Corp"):
        return f"{prefix}:{tr.get(base, base)}{suffix}"

    # Standard Telegram UI label resolved from official .strings / .xml pack
    if base in ui_map:
        resolved = resolve_ui_label(base, platform, ui_map, pack)
        return f"{prefix}:{resolved}{suffix}"

    return val


def localize_script(script: dict, platform: str, lang: str, ui_map: dict, pack: dict, tr: dict, peer_renames: dict, feat: str) -> dict:
    s = copy.deepcopy(script)
    s["language"] = lang
    # Start peer rename (e.g. Sweet Bakery, Premium User)
    start = s.get("start")
    if isinstance(start, dict) and isinstance(start.get("peer"), str) and start["peer"] in peer_renames:
        start["peer"] = peer_renames[start["peer"]]

    for b in s.get("beats", []):
        if b.get("action") == "type" and isinstance(b.get("text"), str):
            b["text"] = tr.get(b["text"], b["text"])
        for tk in ("target", "from", "to"):
            if isinstance(b.get(tk), str):
                b[tk] = localize_target(b[tk], platform, lang, ui_map, pack, tr, peer_renames, feat)
        params = b.get("params")
        if isinstance(params, dict):
            for pk in ("peer", "from"):
                if isinstance(params.get(pk), str) and params[pk] in peer_renames:
                    params[pk] = peer_renames[params[pk]]
            for pk in ("text", "title"):
                if isinstance(params.get(pk), str) and feat != "translations":
                    params[pk] = tr.get(params[pk], params[pk])
            for tk in ("androidTarget", "iosTarget"):
                if isinstance(params.get(tk), str):
                    p = "android" if tk == "androidTarget" else "ios"
                    params[tk] = localize_target(params[tk], p, lang, ui_map, pack, tr, peer_renames, feat)
    return s


def localize_article_md(src_path: str, dst_path: str, tr: dict):
    lines = []
    for raw in open(src_path, encoding="utf-8"):
        stripped = raw.strip()
        if stripped in tr:
            lines.append(tr[stripped] + "\n")
        else:
            lines.append(raw)
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, "w", encoding="utf-8") as f:
        f.writelines(lines)


def localize_teleport_html(src_path: str, dst_path: str, tr: dict, lang: str, rtl: bool):
    html = open(src_path, encoding="utf-8").read()
    dir_attr = ' dir="rtl"' if rtl else ""
    html = html.replace('<html lang="en">', f'<html lang="{lang}"{dir_attr}>')
    s_obj = {
        "d1": tr.get("1 Apr", "1 Apr"),
        "p1": tr.get("EARTH", "EARTH"),
        "tt": tr.get("Travel time: 214 days", "Travel time: 214 days"),
        "d2": tr.get("10 Nov", "10 Nov"),
        "p2": tr.get("MARS", "MARS"),
        "link": "t.me/m/HFyrJH87434",
        "label": tr.get("Contact Tour Operator", "Contact Tour Operator"),
        "note": tr.get("Seats on the next departure are limited.", "Seats on the next departure are limited."),
    }
    new_s_line = f"  var S = {json.dumps(s_obj, ensure_ascii=False)};"
    html = re.sub(r"  var S = \{.*?\n.*?\};", new_s_line, html, count=1)
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, "w", encoding="utf-8") as f:
        f.write(html)


def generate_for_lang(lang_info: dict, features: list, ui_map: dict):
    lang = lang_info["code"]
    tr_path = os.path.join(PACKS_DIR, "translations", f"{lang}.json")
    if not os.path.exists(tr_path):
        raise FileNotFoundError(f"Missing translation file: {tr_path}")
    tr = json.load(open(tr_path, encoding="utf-8"))

    ios_pack = parse_ios_strings(os.path.join(PACKS_DIR, "ios", f"{lang}.strings"))
    and_pack = parse_android_xml(os.path.join(PACKS_DIR, "android", f"{lang}.xml"))

    peer_renames = {
        "Sweet Bakery": tr.get("Sweet Bakery", "Sweet Bakery"),
        "Sweet Bakery 🍰": tr.get("Sweet Bakery 🍰", "Sweet Bakery 🍰"),
        "Premium User": tr.get("Premium User", "Premium User"),
    }

    lang_out = os.path.join(OUT_ROOT, lang)
    os.makedirs(lang_out, exist_ok=True)
    generated = []

    for feat in features:
        src_dir = os.path.join(CLIPS_DIR, feat)
        dst_dir = os.path.join(lang_out, feat)
        os.makedirs(dst_dir, exist_ok=True)

        # Profiles (iOS & Android, including multi-take A/B/owner variants)
        pfs = [
            f for f in sorted(glob.glob(os.path.join(src_dir, "profile*.json")))
            if not any(x in os.path.basename(f) for x in [".stage", ".pre-", ".bak", "viewer", ".ru.", ".ar."])
        ]
        for pf in pfs:
            bn = os.path.basename(pf)
            is_android = ".android" in bn
            raw = json.load(open(pf, encoding="utf-8"))
            loc = translate_profile_obj(raw, tr, feat, lang, peer_renames)
            if feat == "ai_compose":
                fix_ai_compose_profile(loc, tr)
            if is_android:
                loc["appLanguage"] = lang_info["androidLocale"]
                loc["languageFile"] = "lang.xml"
                if isinstance(loc.get("clock"), dict):
                    loc["clock"]["hourFormat"] = "12" if lang_info["hour12"] else "24"
            with open(os.path.join(dst_dir, bn), "w", encoding="utf-8") as f:
                json.dump(loc, f, ensure_ascii=False, indent=2)

        # Scripts (Android root scripts + iOS ios/ scripts)
        for rel, plat in [
            ("script.json", "android"),
            ("script.android.json", "android"),
            ("script.android.A.json", "android"),
            ("script.android.B.json", "android"),
            ("script.S.json", "android"),
            ("script.C.json", "android"),
            ("ios/script.json", "ios"),
            ("ios/A/script.json", "ios"),
            ("ios/B/script.json", "ios"),
            ("ios/S/script.json", "ios"),
            ("ios/C/script.json", "ios"),
        ]:
            sp = os.path.join(src_dir, rel)
            if not os.path.exists(sp):
                continue
            pack = ios_pack if plat == "ios" else and_pack
            raw_s = json.load(open(sp, encoding="utf-8"))
            loc_s = localize_script(raw_s, plat, lang, ui_map, pack, tr, peer_renames, feat)
            dp = os.path.join(dst_dir, rel)
            os.makedirs(os.path.dirname(dp), exist_ok=True)
            with open(dp, "w", encoding="utf-8") as f:
                json.dump(loc_s, f, ensure_ascii=False, indent=2)

        # Special localized data files
        if feat == "rich_formatting" and os.path.exists(os.path.join(src_dir, "article.md")):
            localize_article_md(os.path.join(src_dir, "article.md"), os.path.join(dst_dir, "article.md"), tr)
        if feat == "business_links" and os.path.exists(os.path.join(src_dir, "website/teleport.html")):
            localize_teleport_html(
                os.path.join(src_dir, "website/teleport.html"),
                os.path.join(dst_dir, "website/teleport.html"),
                tr, lang, lang_info["rtl"],
            )

        generated.append(feat)

    manifest = {
        "language": lang_info,
        "features": generated,
        "ios_strings_pack": os.path.relpath(os.path.join(PACKS_DIR, "ios", f"{lang}.strings"), PW),
        "android_xml_pack": os.path.relpath(os.path.join(PACKS_DIR, "android", f"{lang}.xml"), PW),
        "translations_file": os.path.relpath(tr_path, PW),
    }
    with open(os.path.join(lang_out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"  [OK] {lang:8s} ({lang_info['nativeName']}): generated {len(generated)} features -> pipeline/l10n/{lang}/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="Generate all 20 languages x 32 features")
    ap.add_argument("--lang", nargs="+", help="Specific language code(s)")
    ap.add_argument("--feature", nargs="+", help="Specific feature name(s)")
    args = ap.parse_args()

    langs_cfg = json.load(open(os.path.join(PACKS_DIR, "languages.json"), encoding="utf-8"))["languages"]
    ui_map = json.load(open(os.path.join(PACKS_DIR, "ui_targets_map.json"), encoding="utf-8"))["targets"]

    selected_langs = [l for l in langs_cfg if l["code"] != "en"] if args.all or not args.lang else [
        l for l in langs_cfg if l["code"] in args.lang
    ]
    selected_feats = ACTIVE_FEATURES if not args.feature else args.feature

    print(f"Generating l10n bundles: {len(selected_langs)} languages x {len(selected_feats)} features...")
    for li in selected_langs:
        generate_for_lang(li, selected_feats, ui_map)
    print("Done.")


if __name__ == "__main__":
    main()

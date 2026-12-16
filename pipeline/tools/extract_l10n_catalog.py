#!/usr/bin/env python3
"""
Extract the canonical English translatable string catalog across all 32 Telegram Premium
Paywall features (profiles, scripts, rich_formatting/article.md, business_links/website/teleport.html)
following pipeline/docs/user-decisions.md rule G11.
"""
import glob
import json
import os
import re

PW = "@PROJECT@"
OUT = os.path.join(PW, "pipeline/assets/language-packs/catalog.en.json")

ACTIVE_FEATURES = [
    "folder_tags", "business_hours", "business_location", "away_message", "greeting_message",
    "profile_badge", "advanced_chat_management", "business_intro", "business_links", "business_bots",
    "quick_replies", "todo", "voice_to_text", "ai_compose", "animated_emoji", "effects",
    "faster_download", "more_upload", "translations", "message_privacy", "saved_tags",
    "pm_noforwards", "no_ads", "last_seen", "rich_formatting", "wallpapers",
    "infinite_reactions", "peer_colors", "emoji_status", "gifts", "animated_userpics", "message_privacy_legacy",
]

# Non-translatable proper nouns, pack titles, filenames, internal IDs, or non-English originals (per G11)
KEEP_ENGLISH = {
    "Telegram", "8Bit Times", "Digital Nomads", "TeleGamers", "Hero Creator", "Harvard CS50",
    "Traveling Devs", "Dragon Tales", "NY24 Party", "Foodie Friends", "NYC Trip", "VIP",
    "Duck Emoji", "Fox Emoji", "Frog Emoji", "Hand Emoji", "Love Icons", "Mad Emoji",
    "Ninny Emoji", "Robo Emoji", "Skull Emoji", "Telemoji", "Wizard Tiefling",
    "Duckloop", "Duck’s Door", "Residuck Evil", "Design Team", "Hiking Club", "Weekend Plans",
    "Blue Heart", "Yellow Heart", "Chick", "Christmas", "Clown Face", "Diamond", "Dove",
    "Ghost", "Home", "Pink", "Purple", "Smiling Face with Heart-Eyes", "Snowman", "Teacher",
    "Thumbs Down", "Thumbs Up", "Tulip", "Whale", "Woozy Face", "Yawning Face",
    "Budget2022.doc", "Contest.zip", "DataClustering.zip", "Presets.zip", "SimulationFiles.zip",
    "Telegram.apk", "7.6 MB", "t.me/flowersbot24", "/",
    "allStickers", "emoji", "everybody", "lastIncomingEmoji", "lastOutgoing", "sticker",
    "big-angel-cherry", "big-party-duck", "duck-monocle", "frog", "hand-clap",
    "letter-g", "letter-m", "letter-o", "moon", "sun", "sunglasses-pink",
    "tg_superplaceholders_android_2",
    "allergies", "favorites", "feedback", "hours", "menu", "payment", "reservation", "special", "takeout",
    "[needs media] YEP sticker", "[needs media] 👋 sticker",
    "start = end − 61 − D1 (D1 = EN 753 dp scaled by the live layout)",
    "last seen today at 9:41", "Dance of the Knights", "Exploring",
    "Check this site", "Weekend is coming", "🤚 Telemoji", "🤚 Telemoji Fest",
    "I",
}

TRANSLATABLE_LEAF_KEYS = {
    "text", "title", "bio", "caption", "transcription", "address", "about", "label",
    "subtitle", "description", "question", "message", "draft", "buttonText",
    "welcomeTitle", "welcomeMessage", "awayMessage", "greetingMessage",
    "businessIntroTitle", "businessIntroDescription",
}

EMOJI_OR_PUNCT_RE = re.compile(r"^[\W\d_]+$", re.UNICODE)
PURE_TG_EMOJI_RE = re.compile(r"^(?:\[[^\]]+\]\(tg://emoji\?name=[^)]+\)\s*)+$")
NON_ASCII_SCRIPT_RE = re.compile(r"[\u0400-\u04FF\u4E00-\u9FFF\u0600-\u06FF]")


def is_translatable(val: str) -> bool:
    s = val.strip()
    if not s or s in KEEP_ENGLISH:
        return False
    if s.startswith(("assets/", "../", "reactions/", "http://", "https://", "t.me/")):
        return False
    if s.endswith((".jpg", ".png", ".tgs", ".mp4", ".ogg", ".pdf", ".webp", ".json", ".strings", ".xml", ".md", ".html")):
        return False
    if PURE_TG_EMOJI_RE.match(s):
        return False
    if EMOJI_OR_PUNCT_RE.match(s):
        return False
    # Skip non-English original foreign messages in 19_translations (Ukrainian/Chinese/Arabic originals stay foreign!)
    if NON_ASCII_SCRIPT_RE.search(s):
        return False
    return True


def walk(obj, path, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.startswith("_"):
                continue
            # Special: translations.en inside 19_translations!
            if k == "translations" and isinstance(v, dict) and isinstance(v.get("en"), str):
                out.append((f"{path}.translations.en", "translations.en", v["en"]))
                continue
            # Special: tagTitles dict values in saved_tags
            if k == "tagTitles" and isinstance(v, dict):
                for tk, tv in v.items():
                    if isinstance(tv, str):
                        out.append((f"{path}.tagTitles.{tk}", "tagTitle", tv))
                continue
            walk(v, f"{path}.{k}", out)
    elif isinstance(obj, list):
        for v in obj:
            walk(v, f"{path}[]", out)
    elif isinstance(obj, str):
        leaf = path.split(".")[-1].replace("[]", "")
        if leaf in TRANSLATABLE_LEAF_KEYS:
            out.append((path, leaf, obj))


def main():
    catalog = {}  # en_str -> sorted list of feature:kind

    def add(s: str, tag: str):
        if is_translatable(s):
            catalog.setdefault(s, set()).add(tag)

    # G11 explicit translated peer names
    add("Sweet Bakery", "g11:peerName")
    add("Sweet Bakery 🍰", "g11:peerName")
    add("Premium User", "g11:peerName")
    add("Premium", "g11:peerFirstName")
    add("User", "g11:peerLastName")

    for feat in ACTIVE_FEATURES:
        pdir = os.path.join(PW, "pipeline/clips", feat)
        pfs = [
            f for f in sorted(glob.glob(os.path.join(pdir, "profile*.json")))
            if not any(x in os.path.basename(f) for x in [".stage", ".pre-", ".bak", "viewer", ".ru.", ".ar."])
        ]
        for pf in pfs:
            data = json.load(open(pf, encoding="utf-8"))
            found = []
            walk(data, "", found)
            for _kp, kind, val in found:
                # For translations feature, skip the raw foreign posts; only capture translations.en
                if feat == "translations" and kind != "translations.en":
                    continue
                add(val, f"{feat}:{kind}")

        for cand in [
            "script.json", "script.android.json", "script.android.A.json", "script.android.B.json",
            "script.S.json", "script.C.json", "ios/script.json", "ios/A/script.json",
            "ios/B/script.json", "ios/S/script.json", "ios/C/script.json",
        ]:
            sf = os.path.join(pdir, cand)
            if not os.path.exists(sf):
                continue
            data = json.load(open(sf, encoding="utf-8"))
            for b in data.get("beats", []):
                if b.get("action") == "type" and isinstance(b.get("text"), str):
                    add(b["text"], f"{feat}:typed")
                params = b.get("params") or {}
                for pk in ("text", "title", "message"):
                    if isinstance(params.get(pk), str):
                        if feat == "translations":
                            continue
                        add(params[pk], f"{feat}:param.{pk}")

    # business_links website/teleport.html UI strings
    for s in ["1 Apr", "EARTH", "Travel time: 214 days", "10 Nov", "MARS",
              "Contact Tour Operator", "Seats on the next departure are limited."]:
        add(s, "business_links:website")

    # rich_formatting/article.md lines (skip image links, horizontal rules, table align rows)
    art_path = os.path.join(PW, "pipeline/clips/rich_formatting/article.md")
    if os.path.exists(art_path):
        for line in open(art_path, encoding="utf-8"):
            s = line.strip()
            if not s or s.startswith("![") or s == "---" or re.match(r"^\|[\s:\-\|]+\|$", s):
                continue
            add(s, "rich_formatting:article")

    # 19_translations incoming arrival message (Zhao Yimeng) + English translation
    add("I'd recommend Beijing: it's a modern metropolis with towering skyscrapers, yet it also has hutongs and parks to relax in.", "translations:arrival.en")

    out_obj = {
        "_comment": "Canonical English translatable string catalog for all 32 Telegram Premium Paywall features (G11 compliant).",
        "count": len(catalog),
        "entries": {k: sorted(v) for k, v in sorted(catalog.items())},
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out_obj, f, ensure_ascii=False, indent=2)
    print(f"Wrote {OUT}: {len(catalog)} translatable English strings across 32 features")


if __name__ == "__main__":
    main()

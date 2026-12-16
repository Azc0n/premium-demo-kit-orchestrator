#!/usr/bin/env python3
"""effects clip: copy the message-effect files into assets/ and write assets/effects.json (both platforms read it).

Emoji effects: telegram-ios-master/tools/promo-demo/REACTIONS + INTERACTIVE/REACTIONS + INTERACTIVE/<pack>/
  icon   = "1) Эмодзи X/*.tgs" (the bar / grid cell), fallback the MINI "Реакция" TGS (5 packs have no icon)
  effect = "2) SUPER …/*.tgs" (the full-screen effect)
Sticker effects (the picker's "Message Effects"): pipeline/assets/emoji/PREMIUM STICKERS 5/<pack>/<variant>/
  sticker = Sticker.tgs, effect = Premium.tgs
Order: the old clip's bar and grid (storyboard §4), then the rest of the packs.
"""
import json, os, re, shutil, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
REACT = os.path.join(ROOT, "telegram-ios-master/tools/promo-demo/REACTIONS + INTERACTIVE/REACTIONS + INTERACTIVE")
PREM = os.path.join(ROOT, "pipeline/assets/emoji/PREMIUM STICKERS 5")

ORDER = ("👍 👎 ❤️ 🔥 🎉 💩 🥰 👏 😁 🤔 🤯 😱 🤬 😢 🤩 🤮 🙏 👌 🕊️ 🤡 🥱 🍾 😍 🐳 ❤️‍🔥 🌚 🌭 💯 🤣 ⚡️ 🍌 🏆 "
         "💔 🤨 😐 🍓 💋 🖕 😈 😴 😭 🤓 👻 👨‍💻 👀 🎃 🙈 😇 😨 🤝 ✍️ 🤗 🫡 🎅 🎄 ☃️ 💅 🤪 🗿 🆒 💘 🙉 🦄 "
         "😘 💊 🙊 😎 👾 🤷‍♂️").split()

# (pack folder prefix, variant folder prefix, emoticon) — rows of 5 as the old clip's Message Effects where on disk:
# horned devil, cupid, laughing duck, party duck, heart; firework flame, peach, strawberry with gift (tapped), pink
# cat, crocodile; then five more
STICKERS = [
    ("🎃1 MyLittleDevil", "😱👿", "👿"),
    ("2 BadCupid", "😏🥰😍", "🥰"),
    ("4 UtyaDuck", "😂🤣", "😂"),
    ("4 UtyaDuck", "🥳🎉", "🎉"),
    ("2 HeartyHearts", "👌👍", "👍"),
    ("4 Flame", "🥳🎈", "🎆"),
    ("3 LovelyPeachy", "🤩✨", "🍑"),
    ("4 SweetyStrawberry", "🎁🎉", "🎁"),
    ("3 ValentineCat", "❤️😻", "😻"),
    ("4 MrCroco", "🏖", "🏖"),
    ("3 HotCherry", "👍👌", "🍒"),
    ("5 ColoredCats", "❤️💕", "❤️"),
    ("2 HeartyHearts", "😱😨", "🤯"),
    ("2 Colorful Messages", "😂🤣", "🤣"),
    ("4 MrCroco", "🥳🎂", "🎂"),
]


def norm(s):
    return unicodedata.normalize("NFC", s).replace("️", "")


def lead(name):
    """The pack's emoji: the folder name up to the first space, letter or bracket."""
    return re.split(r"[ (A-Za-z]", name, maxsplit=1)[0]


def tgs_in(d, want):
    out = []
    for base, _, files in os.walk(d):
        for f in files:
            if f.lower().endswith(".tgs"):
                out.append(os.path.join(base, f))
    return sorted(p for p in out if want(os.path.relpath(p, d)))


def main():
    packs = {}
    for name in sorted(os.listdir(REACT)):
        if name == "INTERACTIVE" or not os.path.isdir(os.path.join(REACT, name)):
            continue
        packs[norm(lead(name))] = name
    order = [norm(e) for e in ORDER]
    rest = [k for k in packs if k not in order]
    effects, n = [], 0
    for key in order + rest:
        if key not in packs:
            print("no pack for", key, file=sys.stderr)
            continue
        d = os.path.join(REACT, packs[key])
        icon = tgs_in(d, lambda r: r.startswith("1)") and "super" not in r.lower())
        if not icon:
            icon = tgs_in(d, lambda r: "Реакция" in r)
        effect = tgs_in(d, lambda r: "super" in r.lower())
        if not icon or not effect:
            print("incomplete pack", packs[key], file=sys.stderr)
            continue
        n += 1
        emo = lead(packs[key])
        dst = "emoji/%02d" % n
        os.makedirs(os.path.join(HERE, dst), exist_ok=True)
        shutil.copyfile(icon[0], os.path.join(HERE, dst, "icon.tgs"))
        shutil.copyfile(effect[0], os.path.join(HERE, dst, "effect.tgs"))
        effects.append({"id": 0x7e60_0000 + n, "emoticon": emo, "icon": "assets/%s/icon.tgs" % dst,
                        "effect": "assets/%s/effect.tgs" % dst, "source": packs[key]})
    stickers = []
    for i, (pack, variant, emo) in enumerate(STICKERS, 1):
        pd = next(os.path.join(PREM, p) for p in sorted(os.listdir(PREM)) if norm(p).startswith(norm(pack)))
        vd = next(os.path.join(pd, v) for v in sorted(os.listdir(pd)) if norm(v).startswith(norm(variant)))
        dst = "stickers/%02d" % i
        os.makedirs(os.path.join(HERE, dst), exist_ok=True)
        shutil.copyfile(os.path.join(vd, "Sticker.tgs"), os.path.join(HERE, dst, "sticker.tgs"))
        shutil.copyfile(os.path.join(vd, "Premium.tgs"), os.path.join(HERE, dst, "effect.tgs"))
        stickers.append({"id": 0x7e61_0000 + i, "emoticon": emo, "sticker": "assets/%s/sticker.tgs" % dst,
                         "effect": "assets/%s/effect.tgs" % dst, "premium": True,
                         "source": os.path.relpath(vd, PREM)})
    with open(os.path.join(HERE, "effects.json"), "w") as f:
        json.dump({"emoji": effects, "stickers": stickers}, f, ensure_ascii=False, indent=1)
    print(len(effects), "emoji effects,", len(stickers), "sticker effects")


if __name__ == "__main__":
    main()

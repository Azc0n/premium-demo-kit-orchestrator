#!/usr/bin/env python3
"""
One-command multilingual build & verification driver for Telegram Premium Paywall demos.

Renders any (feature, platform, language) clip using the localized bundles produced by
pipeline/tools/generate_l10n.py and the official Telegram language packs in
pipeline/assets/language-packs/.

Handles:
- iOS: switches simulator AppleLocale / AppleLanguages / AppleICUForce12HourTime, passes
  --strings <lang>.strings & --language <lang> & localized profile + script.json, finishes
  (including CoreText-localized "Screenshot Blocked" for pm_noforwards with RTL mirroring),
  and runs finish_clip.py verify.
- Android: materializes an APFS zero-copy staged clip folder with localized profile/script/
  lang.xml + assets, runs record_android.py --no-install, finishes, and verifies.

Usage:
  python3 pipeline/tools/build_l10n.py --feature business_hours --platform ios --lang ru
  python3 pipeline/tools/build_l10n.py --feature business_hours profile_badge --platform android --lang ru ar hi
  python3 pipeline/tools/build_l10n.py --dry-run --all
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

PW = "@PROJECT@"
PACKS_DIR = os.path.join(PW, "pipeline/assets/language-packs")
CLIPS_DIR = os.path.join(PW, "pipeline/clips")
L10N_DIR = os.path.join(PW, "pipeline/l10n")
PY_VENV = os.path.join(PW, "pipeline/.venv/bin/python3")
FINISH = os.path.join(PW, "pipeline/tools/finish_clip.py")
RECORD_IOS = os.path.join(PW, "telegram-ios-master/tools/promo-demo/paywall/record_ios.sh")
TMESSAGES = "@PROJECT@/tmessages-beta-private"

# Per-feature V5 finishing defaults (exact REF frame counts, native V5 transitions, SyncBar lock)
IOS_RECIPES = {
    "business_hours":   {"region": "top", "frames": 210, "and_frames": 210, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 1 --no-retime"},
    "business_location":{"region": "top", "frames": 210, "and_frames": 210, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 1 --no-retime"},
    "away_message":     {"region": "top", "frames": 270, "and_frames": 270, "dissolve": 0,  "loop": False, "norm": "--anchor-beat 3 --anchor-region 0,520,402,83 --still 0.15 --no-retime"},
    "greeting_message": {"region": "top", "frames": 270, "and_frames": 270, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 3 --anchor-region 0,520,402,83 --still 0.15 --no-retime"},
    "folder_tags":      {"region": "top", "frames": 210, "and_frames": 210, "dissolve": 0,  "loop": True,  "norm": "--static --allow-bad"},
    "profile_badge":    {"region": "top", "frames": 300, "and_frames": 300, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 2 --anchor-region 0,40,402,80 --no-retime"},
    "advanced_chat_management": {"region": "top", "frames": 285, "and_frames": 285, "dissolve": 0, "loop": True, "norm": "--anchor-beat 2 --no-retime --allow-bad"},
    "business_intro":   {"region": "top", "frames": 540, "and_frames": 540, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 2 --no-retime --allow-bad"},
    "business_links":   {"region": "top", "frames": 540, "and_frames": 540, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 3 --anchor-region 0,330,402,60 --no-retime"},
    "business_bots":    {"region": "top", "frames": 451, "and_frames": 451, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 3 --anchor-region 100,60,200,80 --no-retime --allow-bad"},
    "quick_replies":    {"region": "top", "frames": 600, "and_frames": 600, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 1 --anchor-region 0,400,402,203 --no-retime --allow-bad"},
    "todo":             {"region": "top", "frames": 600, "and_frames": 600, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 2 --anchor-region 0,500,402,103 --no-retime"},
    "voice_to_text":    {"region": "top", "frames": 660, "and_frames": 660, "dissolve": 0,  "loop": True,  "norm": "--anchor-beat 2 --anchor-region 150,90,105,14 --still 1.0 --threshold 40 --no-retime"},
    "ai_compose":       {"region": "top", "frames": 1170, "and_frames": 1170, "dissolve": 0, "loop": True, "norm": "--anchor-beat 3 --anchor-region 60,535,280,35 --still 1.0 --no-retime --allow-bad"},
    "effects":          {"region": "top", "frames": 1080, "and_frames": 1080, "dissolve": 0, "loop": False, "norm": "--anchor-beat 3 --still 0.5 --no-retime --allow-bad"},
    "animated_emoji":   {"region": "bottom", "frames": 600, "and_frames": 600, "dissolve": 6, "loop": False, "norm": "--anchor-beat 4 --anchor-region 40,485,280,30 --still 2.0 --threshold 40 --no-retime --allow-bad"},
    "faster_download":  {"region": "top", "frames": 540, "and_frames": 540, "dissolve": 0,  "loop": False, "norm": "--anchor-beat 2 --anchor-region 10,90,250,60 --still 0.5 --threshold 40 --no-retime --allow-bad"},
    "more_upload":      {"region": "bottom", "frames": 390, "and_frames": 390, "dissolve": 4, "loop": True, "norm": "--anchor-beat 5 --anchor-region 10,795,55,55 --still 0.5 --threshold 40 --no-retime --allow-bad"},
    "translations":     {"region": "top", "frames": 540, "and_frames": 540, "dissolve": 4, "loop": True, "norm": "--anchor-beat 1 --anchor-region 30,320,300,200 --still 0.5 --threshold 40 --no-retime --allow-bad"},
    "saved_tags":       {"region": "top", "frames": 601, "and_frames": 601, "dissolve": 0,  "loop": False, "norm": "--threshold 40 --still 0.3 --no-retime"},
    "no_ads":           {"region": "bottom", "frames": 280, "and_frames": 280, "dissolve": 6, "loop": False, "norm": "--anchor-beat 1 --anchor-region 0,290,402,260 --still 0.3 --threshold 40 --no-retime --allow-bad"},
    "rich_formatting":  {"region": "top", "frames": 840, "and_frames": 840, "dissolve": 0,  "loop": False, "norm": "--anchor-beat 4 --anchor-region 0,420,402,183 --still 0.3 --threshold 40 --no-retime --allow-bad"},
    "wallpapers":       {"region": "top", "frames": 930, "and_frames": 870, "dissolve": 0,  "loop": False, "norm": "--anchor-beat 6 --anchor-region 0,54,402,64 --still 0.3 --threshold 40 --no-retime --allow-bad"},
    "infinite_reactions":{"region": "top", "frames": 990, "and_frames": 1260, "dissolve": 0, "loop": False, "norm": "--anchor-beat 5 --anchor-region 15,65,120,40 --still 0.3 --threshold 40 --no-retime --allow-bad"},
    "peer_colors":      {"region": "top", "frames": 420, "and_frames": 420, "dissolve": 4,  "loop": False, "norm": "--anchor-beat 1 --anchor-region 20,520,360,60 --still 0.3 --threshold 40 --no-retime --allow-bad"},
    "emoji_status":     {"region": "top", "frames": 1201, "and_frames": 1170, "dissolve": 0, "loop": False, "norm": "--anchor-beat 1 --anchor-offset 0.03 --still 0.3 --threshold 40 --no-retime --allow-bad"},
    "gifts":            {"region": "top", "frames": 1140, "and_frames": 1140, "dissolve": 8, "loop": False, "norm": "--anchor-beat 1 --anchor-region 100,54,200,50 --still 0.3 --threshold 40 --no-retime --allow-bad"},
    "animated_userpics":{"region": "top", "frames": 480, "and_frames": 480, "dissolve": 0,  "loop": False, "norm": "--anchor-beat 4 --anchor-region 100,60,200,80 --still 0.3 --threshold 40 --no-retime --allow-bad"},
    "pm_noforwards":    {"region": "top", "frames": 780, "and_frames": 780, "dissolve": 6, "loop": False, "norm": "--threshold 40 --still 0.3 --no-retime --allow-bad", "scene": True},
    "message_privacy":  {"region": "top", "frames": 990, "and_frames": 990, "dissolve": 0,  "loop": False, "composite": "cube",
                         "takes": [("S", "profile.owner.{plat}.json", "ios/S", "script.S.json"),
                                   ("C", "profile.{plat}.json", "ios/C", "script.C.json")],
                         "timeline": "S:0-59,cube:S>B:60-90:left,B:91-179,cube:B>S:180-210:right,S:211-389,cube:S>C:390-419:left,C:420-959,cube:C>S@0:960-989:right"},
    "last_seen":        {"region": "top", "frames": 990, "and_frames": 990, "dissolve": 0,  "loop": False, "composite": "swap",
                         "takes": [("A", "profile.{plat}.A.json", "ios/A", "script.android.A.json"),
                                   ("B", "profile.{plat}.B.json", "ios/B", "script.android.B.json")],
                         "timeline": "A:0-448,swap:A@448>B:449-481:up,B:482-958,swap:B@958>A@0:959-975:up,A@0:976-989"},
    "message_privacy_legacy": {"region": "top", "frames": 630, "and_frames": 630, "dissolve": 0, "loop": False, "composite": "flip+lockclick",
                         "takes": [("A", "profile.{plat}.A.json", "ios/A", "script.android.A.json"),
                                   ("B", "profile.{plat}.B.json", "ios/B", "script.android.B.json")],
                         "timeline": "A:0-379,flip:A@379>B@60:380-435:left,lockclick:B@60:436-564:32,flip:B@60>A@0:565-612:right,A@0:613-629"},
}


def load_langs():
    return {l["code"]: l for l in json.load(open(os.path.join(PACKS_DIR, "languages.json"), encoding="utf-8"))["languages"]}


def stage_workspace(feat: str, lang: str, platform: str) -> str:
    """Create a clean APFS-cloned staging folder with assets + localized profile/script/lang.xml."""
    src_clip = os.path.join(CLIPS_DIR, feat)
    loc_clip = os.path.join(L10N_DIR, lang, feat)
    stage = os.path.join(L10N_DIR, ".stage", f"{feat}_{lang}_{platform}")
    if os.path.exists(stage):
        shutil.rmtree(stage)
    os.makedirs(stage, exist_ok=True)

    # APFS zero-copy clone of media/assets directories (skipping out/drafts/backups)
    for name in os.listdir(src_clip):
        if name in ("out", "drafts", "clips", "gallery", "__pycache__", ".DS_Store") or name.startswith(("drafts-", "android-take", "delivered")):
            continue
        src_p = os.path.join(src_clip, name)
        dst_p = os.path.join(stage, name)
        if os.path.isdir(src_p):
            subprocess.run(["cp", "-Rc", src_p, dst_p], check=True)
        elif not name.endswith((".mp4", ".mov", ".webm", ".log", ".png")):
            subprocess.run(["cp", "-c", src_p, dst_p], check=True)

    # Overlay localized JSON/MD/HTML files on top
    for root, _dirs, files in os.walk(loc_clip):
        rel_dir = os.path.relpath(root, loc_clip)
        for fn in files:
            src_f = os.path.join(root, fn)
            dst_f = os.path.join(stage, rel_dir, fn) if rel_dir != "." else os.path.join(stage, fn)
            os.makedirs(os.path.dirname(dst_f), exist_ok=True)
            shutil.copy2(src_f, dst_f)

    # Copy official Android XML language pack as lang.xml
    and_xml = os.path.join(PACKS_DIR, "android", f"{lang}.xml")
    if os.path.exists(and_xml):
        shutil.copy2(and_xml, os.path.join(stage, "lang.xml"))

    return stage


def configure_ios_sim_locale(udid: str, lang_info: dict):
    locale = lang_info["iosLocale"]
    lang_code = lang_info["iosLanguage"]
    force12 = "true" if lang_info["hour12"] else "false"
    subprocess.run(["xcrun", "simctl", "spawn", udid, "defaults", "write", ".GlobalPreferences", "AppleLocale", "-string", locale], check=True)
    subprocess.run(["xcrun", "simctl", "spawn", udid, "defaults", "write", ".GlobalPreferences", "AppleLanguages", "-array", lang_code], check=True)
    subprocess.run(["xcrun", "simctl", "spawn", udid, "defaults", "write", ".GlobalPreferences", "AppleICUForce12HourTime", "-bool", force12], check=True)


def run_ios(feat: str, lang_info: dict, out_dir: str, no_install: bool, dry_run: bool):
    lang = lang_info["code"]
    strings_file = os.path.join(PACKS_DIR, "ios", f"{lang}.strings")
    udid = open(os.path.join(PW, "pipeline/tools/sim-udid.txt")).read().strip()
    recipe = IOS_RECIPES.get(feat, {"region": "top", "frames": 0, "dissolve": 0, "loop": False, "norm": "--anchor-beat 1 --no-retime"})
    out_mp4 = os.path.join(out_dir, f"{feat}.ios.{lang}.mp4")

    if dry_run:
        mode = recipe.get("composite") or ("scene:" + lang_info["screenshotBlocked"] if recipe.get("scene") else "single")
        print(f"[DRY-RUN] iOS {feat} [{mode}] ({lang} / {lang_info['iosLocale']} / 12h={lang_info['hour12']}) -> {out_mp4}")
        return True

    stage = stage_workspace(feat, lang, "ios")
    os.makedirs(out_dir, exist_ok=True)
    configure_ios_sim_locale(udid, lang_info)
    env = os.environ.copy()
    env["PATH"] = f"{PW}/pipeline/bin:" + env.get("PATH", "")

    if recipe.get("composite"):
        take_args, tap_args = [], []
        for tag, prof_tpl, ios_sub, _and_s in recipe["takes"]:
            prof_p = os.path.join(stage, prof_tpl.format(plat="ios"))
            if not os.path.exists(prof_p):
                prof_p = os.path.join(stage, "profile.ios.json")
            t_out = os.path.join(stage, f"ios_out_{tag}")
            os.makedirs(t_out, exist_ok=True)
            cmd = [RECORD_IOS, os.path.join(stage, ios_sub), "--profile", prof_p, "--strings", strings_file,
                   "--language", lang_info["iosLanguage"], "--out", t_out, "--release", "--udid", udid, "--normalize", "--no-retime"]
            if no_install:
                cmd.append("--no-install")
            if subprocess.run(cmd, env=env).returncode != 0:
                return False
            take_args += ["--take", f"{tag}={os.path.join(t_out, 'take.mp4')}"]
            if feat == "message_privacy" and tag == "C":
                take_args += ["--take", f"B={os.path.join(t_out, 'take.mp4')}"]
            tap_args += ["--taps", f"{tag}={os.path.join(t_out, 'taps.json')}"]
        comp_mkv = os.path.join(stage, "composed.mkv")
        taps_out = os.path.join(stage, "composed.taps.json")
        subprocess.run([PY_VENV, FINISH, "compose", *take_args, *tap_args, "--timeline", recipe["timeline"],
                        "--region", recipe["region"], "--out", comp_mkv, "--taps-out", taps_out], env=env, check=True)
        subprocess.run([PY_VENV, FINISH, "finish", "--in", comp_mkv, "--out", out_mp4, "--region", recipe["region"],
                        "--frames", str(recipe["frames"]), "--taps", taps_out, "--seam", "force"], env=env, check=True)
        v = subprocess.run([PY_VENV, FINISH, "verify", "--in", out_mp4, "--loop", "--status-bar", "ios",
                            "--taps", taps_out, "--sheet", out_mp4 + ".contact.png"], env=env)
        return v.returncode == 0

    take_out = os.path.join(stage, "ios_out")
    os.makedirs(take_out, exist_ok=True)

    cmd = [
        RECORD_IOS, os.path.join(stage, "ios"),
        "--profile", os.path.join(stage, "profile.ios.json"),
        "--strings", strings_file,
        "--language", lang_info["iosLanguage"],
        "--out", take_out,
        "--release",
        "--udid", udid,
        "--normalize", recipe["norm"],
    ]
    if no_install:
        cmd.append("--no-install")
    if recipe["loop"]:
        cmd.append("--loop")

    print(f"==> Recording iOS {feat} [{lang}]...")
    res = subprocess.run(cmd, env=env)
    if res.returncode != 0 or not os.path.exists(os.path.join(take_out, "take.mp4")):
        print(f"[FAIL] iOS record failed for {feat} [{lang}] (rc={res.returncode})")
        return False

    fin_in = os.path.join(take_out, "take.mp4")
    if recipe.get("scene"):
        scene_mkv = os.path.join(take_out, "with_scene.mkv")
        sc = [PY_VENV, FINISH, "scene", "--in", fin_in, "--out", scene_mkv, "--region", recipe["region"],
              "--label", lang_info["screenshotBlocked"]]
        if lang_info["rtl"]:
            sc.append("--rtl")
        subprocess.run(sc, env=env, check=True)
        fin_in = scene_mkv

    fin = [
        PY_VENV, FINISH, "finish",
        "--in", fin_in,
        "--out", out_mp4,
        "--region", recipe["region"],
        "--taps", os.path.join(take_out, "taps.json"),
        "--seam", "force", "--allow-seam",
    ]
    if recipe["frames"]:
        fin += ["--frames", str(recipe["frames"])]
    if recipe["dissolve"]:
        fin += ["--dissolve-to-start", str(recipe["dissolve"])]
    if recipe.get("avatar_pop"):
        apop = os.path.join(stage, recipe["avatar_pop"].format(plat="ios"))
        if os.path.exists(apop):
            fin += ["--avatar-pop", apop]
    subprocess.run(fin, env=env, check=True)

    ver = [
        PY_VENV, FINISH, "verify",
        "--in", out_mp4, "--loop",
        "--taps", os.path.join(take_out, "taps.json"),
        "--sheet", out_mp4 + ".contact.png",
    ]
    if recipe["region"] == "top":
        ver += ["--status-bar", "ios"]
    v = subprocess.run(ver, env=env)
    return v.returncode == 0


def run_android(feat: str, lang_info: dict, out_dir: str, dry_run: bool):
    lang = lang_info["code"]
    recipe = IOS_RECIPES.get(feat, {"region": "top", "frames": 0})
    out_mp4 = os.path.join(out_dir, f"{feat}.android.{lang}.mp4")
    if dry_run:
        mode = recipe.get("composite") or ("scene:" + lang_info["screenshotBlocked"] if recipe.get("scene") else "single")
        print(f"[DRY-RUN] Android {feat} [{mode}] ({lang} / {lang_info['androidLocale']} / 12h={lang_info['hour12']}) -> {out_mp4}")
        return True

    stage = stage_workspace(feat, lang, "android")
    os.makedirs(out_dir, exist_ok=True)
    env = os.environ.copy()
    env["PATH"] = f"{PW}/pipeline/bin:" + env.get("PATH", "")

    if recipe.get("composite"):
        take_args, tap_args = [], []
        for tag, prof_tpl, _ios_sub, _and_s in recipe["takes"]:
            prof_name = prof_tpl.format(plat="android")
            cmd = (
                f'cd "{TMESSAGES}" && source Tools/promo-demo/android-env.sh && '
                f'.scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "{stage}" '
                f'--profile {prof_name} --lang {lang}{tag} --retries 1 --no-install --seam none --skip-finish'
            )
            if subprocess.run(["bash", "-c", cmd]).returncode != 0:
                return False
            cut = os.path.join(stage, "out", f"{feat}.android.{lang}{tag}.cut.mov")
            taps = os.path.join(stage, "out", f"{feat}.android.{lang}{tag}.taps.json")
            take_args += ["--take", f"{tag}={cut}"]
            if feat == "message_privacy" and tag == "C":
                take_args += ["--take", f"B={cut}"]
            tap_args += ["--taps", f"{tag}={taps}"]
        comp_mkv = os.path.join(stage, "out", f"{feat}.android.{lang}.composed.mkv")
        taps_out = os.path.join(stage, "out", f"{feat}.android.{lang}.taps.json")
        subprocess.run([PY_VENV, FINISH, "compose", *take_args, *tap_args, "--timeline", recipe["timeline"],
                        "--region", recipe["region"], "--out", comp_mkv, "--taps-out", taps_out], env=env, check=True)
        subprocess.run([PY_VENV, FINISH, "finish", "--in", comp_mkv, "--out", out_mp4, "--region", recipe["region"],
                        "--frames", str(recipe["frames"]), "--taps", taps_out, "--seam", "force"], env=env, check=True)
        v = subprocess.run([PY_VENV, FINISH, "verify", "--in", out_mp4, "--loop", "--status-bar", "android",
                            "--taps", taps_out, "--sheet", out_mp4 + ".contact.png"], env=env)
        return v.returncode == 0

    if recipe.get("scene"):
        cmd = (
            f'cd "{TMESSAGES}" && source Tools/promo-demo/android-env.sh && '
            f'.scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "{stage}" '
            f'--profile profile.android.json --lang {lang} --retries 1 --no-install --seam none --skip-finish'
        )
        print(f"==> Recording Android {feat} [{lang}] (scene)...")
        if subprocess.run(["bash", "-c", cmd]).returncode != 0:
            return False
        cut = os.path.join(stage, "out", f"{feat}.android.{lang}.cut.mov")
        taps = os.path.join(stage, "out", f"{feat}.android.{lang}.taps.json")
        scene_mkv = os.path.join(stage, "out", f"{feat}.android.{lang}.scene.mkv")
        sc = [PY_VENV, FINISH, "scene", "--in", cut, "--out", scene_mkv, "--region", recipe["region"],
              "--label", lang_info["screenshotBlocked"]]
        if lang_info["rtl"]:
            sc.append("--rtl")
        subprocess.run(sc, env=env, check=True)
        subprocess.run([PY_VENV, FINISH, "finish", "--in", scene_mkv, "--out", out_mp4, "--region", recipe["region"],
                        "--frames", str(recipe["frames"]), "--taps", taps, "--seam", "force"], env=env, check=True)
        v = subprocess.run([PY_VENV, FINISH, "verify", "--in", out_mp4, "--loop", "--status-bar", "android",
                            "--taps", taps, "--sheet", out_mp4 + ".contact.png"], env=env)
        return v.returncode == 0

    cmd = (
        f'cd "{TMESSAGES}" && source Tools/promo-demo/android-env.sh && '
        f'.scratch/venv/bin/python3 Tools/promo-demo/paywall/record_android.py "{stage}" '
        f'--profile profile.android.json --lang {lang} --retries 1 --no-install --seam force --allow-seam'
    )
    print(f"==> Recording Android {feat} [{lang}]...")
    res = subprocess.run(["bash", "-c", cmd])
    built = os.path.join(stage, "out", f"{feat}.android.{lang}.mp4")
    if not os.path.exists(built):
        built = os.path.join(stage, "out", f"{os.path.basename(stage)}.android.{lang}.mp4")
    if os.path.exists(built):
        shutil.copy2(built, out_mp4)
        sheet = built + ".contact.png"
        if os.path.exists(sheet):
            shutil.copy2(sheet, out_mp4 + ".contact.png")
        print(f"  [OK] {out_mp4}")
        return True
    print(f"  [FAIL] Android output missing for {feat} [{lang}] (rc={res.returncode})")
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feature", nargs="+", required=False, default=[])
    ap.add_argument("--platform", choices=["ios", "android", "both"], default="both")
    ap.add_argument("--lang", nargs="+", required=False, default=[])
    ap.add_argument("--all", action="store_true", help="Target all 32 features x 20 languages")
    ap.add_argument("--out-dir", default=os.path.join(PW, "review-v5/l10n"))
    ap.add_argument("--no-install", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    langs = load_langs()
    target_langs = [c for c in langs if c != "en"] if (args.all or not args.lang) else args.lang
    target_feats = list(IOS_RECIPES.keys()) if (args.all or not args.feature) else args.feature

    ok = 0
    total = 0
    for lang in target_langs:
        li = langs[lang]
        for feat in target_feats:
            if args.platform in ("android", "both"):
                total += 1
                if run_android(feat, li, args.out_dir, args.dry_run):
                    ok += 1
            if args.platform in ("ios", "both"):
                total += 1
                if run_ios(feat, li, args.out_dir, args.no_install, args.dry_run):
                    ok += 1
    print(f"Summary: {ok}/{total} succeeded.")
    sys.exit(0 if ok == total else 1)


if __name__ == "__main__":
    main()

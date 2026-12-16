#!/usr/bin/env python3
"""Apply (or only check) a clip's staged stage-2 proposal: pipeline/stage2/<feature>/<platform>/hooks.json.

    stage2_apply.py <feature> <ios|android> [--check] [--only clip|code]

hooks.json: {"clipFiles": [{"from", "to"}], "newFiles": [{"from", "to"}], "edits": [{"file", "old", "new", "why"}]}
`from` is relative to the staging folder; clipFiles' `to` to the clip folder; newFiles' `to` and edits' `file` to the
platform tree (telegram-ios-master / tmessages-beta-private). Every edit's `old` must occur exactly once in the file
as it is after the edits before it. --check changes nothing and prints every problem (exit 1 if any). Applying backs
up each replaced clip file once as <name>.pre-stage2 and writes stage2/<platform>/APPLIED.txt.
"""
import argparse
import json
import os
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TREES = {"ios": os.path.join(ROOT, "telegram-ios-master"), "android": os.path.join(ROOT, "tmessages-beta-private")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("feature")
    ap.add_argument("platform", choices=["ios", "android"])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--only", choices=["clip", "code"])
    args = ap.parse_args()
    clip = os.path.join(ROOT, "pipeline", "clips", args.feature)
    stage = os.path.join(ROOT, "pipeline", "stage2", args.feature, args.platform)
    tree = TREES[args.platform]
    path = os.path.join(stage, "hooks.json")
    if not os.path.exists(path):
        sys.exit(f"no {path}")
    hooks = json.load(open(path, encoding="utf-8"))
    problems, plan = [], []

    def inside(base, rel):
        full = os.path.normpath(os.path.join(base, rel))
        if not (full == base or full.startswith(base + os.sep)):
            problems.append(f"path escapes its root: {rel}")
        return full

    if args.only != "code":
        for item in hooks.get("clipFiles", []):
            src, dst = inside(stage, item["from"]), inside(clip, item["to"])
            if not os.path.exists(src):
                problems.append(f"clipFiles: missing {item['from']}")
                continue
            if src.endswith(".json"):
                try:
                    json.load(open(src, encoding="utf-8"))
                except Exception as e:
                    problems.append(f"clipFiles: {item['from']} is not valid JSON: {e}")
            plan.append(("clip", src, dst))
    if args.only != "clip":
        for item in hooks.get("newFiles", []):
            src, dst = inside(stage, item["from"]), inside(tree, item["to"])
            if not os.path.exists(src):
                problems.append(f"newFiles: missing {item['from']}")
                continue
            if os.path.exists(dst) and open(dst, "rb").read() != open(src, "rb").read():
                problems.append(f"newFiles: {item['to']} already exists with other content")
            plan.append(("new", src, dst))
        contents = {}
        for n, item in enumerate(hooks.get("edits", [])):
            full = inside(tree, item["file"])
            if full not in contents:
                if not os.path.exists(full):
                    problems.append(f"edits[{n}]: no file {item['file']}")
                    continue
                contents[full] = open(full, encoding="utf-8").read()
            text = contents[full]
            if item["new"] in text and item["old"] not in item["new"]:
                # already applied (idempotent re-run)
                continue
            count = text.count(item["old"])
            if count == 0 and item["new"] in text:
                continue
            if count != 1:
                problems.append(f"edits[{n}] {item['file']}: `old` occurs {count} times (must be 1): {item['old'][:90]!r}")
                continue
            contents[full] = text.replace(item["old"], item["new"])
        for full, text in contents.items():
            plan.append(("edit", text, full))

    for p in problems:
        print("PROBLEM:", p)
    summary = f"{args.feature} {args.platform}: {sum(1 for k, _, _ in plan if k == 'clip')} clip files, " \
              f"{sum(1 for k, _, _ in plan if k == 'new')} new files, {len(hooks.get('edits', [])) if args.only != 'clip' else 0} edits, {len(problems)} problems"
    if args.check or problems:
        print(("CHECK " if args.check else "NOT APPLIED ") + summary)
        sys.exit(1 if problems else 0)
    applied = []
    for kind, a, dst in plan:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if kind == "edit":
            if open(dst, encoding="utf-8").read() != a:
                open(dst, "w", encoding="utf-8").write(a)
                applied.append("edited " + os.path.relpath(dst, ROOT))
        else:
            if kind == "clip" and os.path.exists(dst) and not os.path.exists(dst + ".pre-stage2"):
                shutil.copy2(dst, dst + ".pre-stage2")
            if not os.path.exists(dst) or open(dst, "rb").read() != open(a, "rb").read():
                shutil.copy2(a, dst)
                applied.append(("copied " if kind == "clip" else "added ") + os.path.relpath(dst, ROOT))
    with open(os.path.join(stage, "APPLIED.txt"), "a", encoding="utf-8") as fh:
        fh.write(time.strftime("%Y-%m-%d %H:%M:%S") + (f" --only {args.only}" if args.only else "") + "\n" + "\n".join("  " + a for a in applied) + "\n")
    print("APPLIED " + summary)
    for a in applied:
        print("  " + a)


if __name__ == "__main__":
    main()

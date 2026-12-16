#!/usr/bin/env python3
"""Materialize only the pinned Android dependencies from a local source tree."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent

def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            sha.update(block)
    return sha.hexdigest()

def checked_path(root, rel):
    p = root / rel
    if rel.is_absolute() or ".." in rel.parts or ".git" in rel.parts or p.resolve() != p:
        raise SystemExit(f"Unsafe path or symlink in dependency list: {rel}")
    return p

def copy_verified(src, dest, expected):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as fp:
        tmp = Path(fp.name)
    try:
        shutil.copyfile(src, tmp)
        if digest(tmp) != expected:
            raise SystemExit(f"Source changed during copy: {src.name}")
        tmp.chmod(0o755 if os.access(src, os.X_OK) else 0o644)
        # Fail if someone created a file at the destination in the meantime.
        os.link(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    opts = ap.add_mutually_exclusive_group(required=True)
    opts.add_argument("--from-dir", type=Path, metavar="CLIENT", help="Copy pinned files from CLIENT")
    opts.add_argument("--check", action="store_true", help="Verify the current client")
    opts.add_argument("--verify-source", type=Path, metavar="CLIENT", help="Check another client without writing")
    args = ap.parse_args()
    lock = json.loads((HERE / "dependencies.lock.json").read_text(encoding="utf-8"))
    listing = HERE / "dependencies.tsv"
    if digest(listing) != lock["listSHA256"]:
        raise SystemExit("Dependency listing does not match the lock.")
    source = (args.from_dir or args.verify_source or HERE).expanduser().resolve(strict=True)
    rows = listing.read_text(encoding="utf-8").splitlines()[1:]
    if len(rows) != sum(g["files"] for g in lock["groups"]):
        raise SystemExit("Dependency count mismatch.")
    pending, errors = [], []
    for item in rows:
        sha, size, name = item.split("\t", 2)
        rel = Path(name)
        src = checked_path(source, rel)
        dest = checked_path(HERE, rel)
        if not src.is_file() or src.stat().st_size != int(size) or digest(src) != sha:
            errors.append(f"Missing or different input: {name}")
        elif args.from_dir:
            if not dest.exists():
                pending.append((src, dest, sha))
            elif not dest.is_file() or digest(dest) != sha:
                errors.append(f"Local file differs, refusing to overwrite: {name}")
    if errors:
        print("\n".join(errors[:15]), file=sys.stderr)
        raise SystemExit(f"{len(errors)} missing or mismatching files. No dependencies were copied.")
    for src, dst, sha in pending:
        copy_verified(src, dst, sha)
    properties = HERE / "gradle.properties"
    if args.from_dir and not properties.exists():
        template = HERE / "gradle.properties.example"
        copy_verified(template, properties, digest(template))
    if args.check and not properties.is_file():
        raise SystemExit("Missing gradle.properties. Copy gradle.properties.example before building.")
    print(f"Verified {len(rows)} Android dependencies. Copied {len(pending)}.")

if __name__ == "__main__":
    main()

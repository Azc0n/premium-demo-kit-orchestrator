#!/usr/bin/env python3
"""Restore the optional host-test data from tinyasr. Not required for an iOS app build."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'tinyasr' / 'models'
SOURCE = 'https://github.com/dkaraush/tinyasr.git'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, help='Existing local tinyasr checkout or bare repository')
    parser.add_argument('--check', action='store_true', help='Only verify local files. Never downloads anything.')
    args = parser.parse_args()
    lock = json.loads((HERE / 'models.lock.json').read_text())
    missing = []
    for filename, expected in lock['files'].items():
        if Path(filename).name != filename or not filename.endswith('.gz'):
            raise SystemExit('Invalid model filename')
        path = TARGET / filename
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise SystemExit(f'Checksum mismatch for {filename}. Existing file preserved.')
        else:
            missing.append((filename, expected))
    if not missing:
        print(f"Verified {len(lock['files'])} models")
        return
    if args.check:
        raise SystemExit(f'Missing {len(missing)} host-test models')
    revision = lock['commit']
    TARGET.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TARGET) as temp:
        root = Path(temp)
        repo = args.repository or root / 'source.git'
        if args.repository is None:
            subprocess.run(['git', 'init', '--quiet', '--bare', str(repo)], check=True)
            subprocess.run(['git', '-C', str(repo), 'fetch', '--no-tags', '--depth=1', SOURCE, revision], check=True)
        for filename, expected in missing:
            blob = subprocess.check_output(['git', '-C', str(repo), 'cat-file', 'blob', f'{revision}:models/{filename}'])
            if hashlib.sha256(blob).hexdigest() != expected:
                raise SystemExit(f'Checksum mismatch for {filename}')
            (root / filename).write_bytes(blob)
        for filename, _ in missing:
            (root / filename).rename(TARGET / filename)
    print(f'Restored {len(missing)} host-test models')


if __name__ == '__main__':
    main()

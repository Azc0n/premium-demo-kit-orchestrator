"""Build a standalone Review 9 and an optional viewer for the earlier cuts."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED


def collect(data):
    movies = {}
    for show in data['shows']:
        for tracks in show['tracks'].values():
            for meta in tracks.values():
                path = Path(meta['file'])
                if path.is_absolute() or '..' in path.parts or path.suffix != '.mp4':
                    raise ValueError(path)
                if movies.setdefault(path, meta['sha256']) != meta['sha256']:
                    raise ValueError('Conflicting hash ' + str(path))
    return movies


def render(data):
    s = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return Path(__file__).with_name('index.html').read_text().replace('/*DATA*/', s)


def archive(base, output, movies, docs):
    temp = output.with_suffix('.part')
    with ZipFile(temp, 'w', allowZip64=False) as z:
        for name, contents in docs.items():
            z.writestr('Review-9/' + name, contents, compress_type=ZIP_DEFLATED)
        for path, expected in sorted(movies.items()):
            source = base / path
            if source.is_symlink() or not source.resolve().is_relative_to(base):
                raise ValueError(path)
            payload = source.read_bytes()
            if sha256(payload).hexdigest() != expected:
                raise ValueError(path)
            z.writestr('Review-9/' + str(path), payload, compress_type=ZIP_STORED)
    with ZipFile(temp) as z:
        broken = z.testzip()
        if broken:
            raise ValueError(broken)
    if temp.stat().st_size >= 2_000_000_000:
        raise ValueError('Release asset too large')
    temp.replace(output)
    digest = sha256()
    with output.open('rb') as f:
        for chunk in iter(lambda: f.read(4 << 20), b''):
            digest.update(chunk)
    print(output.name, len(movies), 'movies', output.stat().st_size, digest.hexdigest(), flush=True)
    return digest.hexdigest() + '  ' + output.name + '\n'


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('review', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    root, out = args.review.resolve(), args.dest.resolve()
    out.mkdir(exist_ok=True, parents=True)
    data = json.loads((root / 'clips.json').read_text())
    if data['edition'] != 9 or len(data['shows']) != 32 or render(data) != (root / 'index.html').read_text():
        raise ValueError('Rebuild the review before packaging')
    core = deepcopy(data)
    for show in core['shows']:
        for tracks in show['tracks'].values():
            for label in ('previous', 'sixth', 'seventh'):
                tracks.pop(label, None)
    primary, all_movies = collect(core), collect(data)
    extra = {p: h for p, h in all_movies.items() if p not in primary}
    docs = {name: (root / name).read_text() for name in ('checks.json', 'motion.json', 'README.md')}
    docs['index.html'] = render(core)
    docs['clips.json'] = json.dumps(core, ensure_ascii=False, indent=1) + '\n'
    sums = archive(root, out / 'Review-9.zip', primary, docs)
    history = {'history.html': render(data), 'history.json': (root / 'clips.json').read_text()}
    sums += archive(root, out / 'Review-9-history.zip', extra, history)
    (out / 'SHA256SUMS.txt').write_text(sums)


if __name__ == '__main__':
    main()

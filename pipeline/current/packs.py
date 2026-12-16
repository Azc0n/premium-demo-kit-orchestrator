"""Install the curated TGS sets in a prepared demo project. No network access."""
import hashlib
import json
import tempfile
from pathlib import Path

LIB = Path(__file__).resolve().with_name('packs')
SCENES = ('emoji_status', 'animated_emoji', 'infinite_reactions')


def _inside(root, dest):
    dest.resolve().relative_to(root)
    return dest


def _catalog():
    data = json.loads((LIB / 'index.json').read_text())
    assets = {}
    for pack in data:
        for item in pack['items']:
            path = _inside(LIB, LIB / pack['shortName'] / item['source'])
            body = path.read_bytes()
            h = hashlib.sha256(body).hexdigest()
            if h != item['sha256'] or h in assets:
                raise ValueError(f'Changed or duplicate TGS file {path}')
            assets[h] = body
    return data, assets


def _write(path, body):
    if path.exists() and path.read_bytes() == body:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(body)
    temp = Path(f.name)
    temp.chmod(0o644)
    temp.replace(path)


def apply(root):
    """Append, never reorder, the packs in all three native emoji pickers."""
    root = Path(root).resolve()
    pipeline = root / 'pipeline'
    source = _inside(root, pipeline / 'review5-ios' / 'takes.json')
    if (root / '.git').exists() or '@STUDIO@' in source.read_text():
        raise ValueError('Use a prepared project copy from tools/prepare.py')
    takes = json.loads(source.read_text())
    catalog, assets = _catalog()
    copies, profiles, result = {}, {}, {}
    for clip in SCENES:
        ios = root / takes[clip]['options']['qr-assets'] / 'qr-studio.json'
        android = pipeline / 'review5-android' / 'clips' / clip / 'profile.android.json'
        for os, path, key in [('iOS', ios, 'packs'), ('Android', android, 'emojiPacks')]:
            path = _inside(root, path)
            original = path.read_text()
            if '@PROJECT@' in original:
                raise ValueError(f'Unexpanded project path in {path}')
            config = json.loads(original)
            packs = config[key]
            existing = {item.get('shortName', item['title']): item for item in packs}
            for pack in catalog:
                name = pack['shortName']
                directory = ('packs6/' if os == 'iOS' else 'assets/packs6/') + name
                group = dict(title=pack['title'], shortName=name)
                if os == 'iOS':
                    group['emoji'] = []
                else:
                    group['dir'] = directory
                for idx, item in enumerate(pack['items'], 1):
                    alt = item['alt']
                    rel = f'{directory}/{idx:02d}_{alt}.tgs'
                    copies[_inside(root, path.parent / rel)] = assets[item['sha256']]
                    if os == 'iOS':
                        group['emoji'].append(dict(name=f'r6-{name}-{idx:02d}', emoji=alt, file=rel))
                if name in existing:
                    if existing[name] != group:
                        raise ValueError(f'Pack name already in use: {path} / {name}')
                else:
                    packs.append(group)
            if len(packs) < 16:
                raise ValueError(f'Expected at least 16 packs in {path}')
            profiles[path] = (json.dumps(config, ensure_ascii=False, indent=2) + '\n').encode()
            result[os + '/' + clip] = len(packs)
    for path, payload in copies.items():
        _write(path, payload)
    for path, payload in profiles.items():
        _write(path, payload)
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    print(apply(parser.parse_args().project))

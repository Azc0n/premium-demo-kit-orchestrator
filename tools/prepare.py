#!/usr/bin/env python3
"""Create an isolated, relocatable capture project. Python 3.9+, no network or simulator."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MEDIA = {'.tgs','.webm','.webp','.gif','.jpg','.jpeg','.png','.mp4','.mov','.m4a','.mp3','.ogg','.wav','.svg','.heic','.pdf','.lottie','.aac','.json','.html','.strings','.xml','.zip','.doc','.scn','.stripped'}
TEXT = {'.sh','.zsh','.py','.json','.js','.html','.md','.tsv','.txt','.swift','.strings','.xml','.css','.svg'}
def sha(f):
    h = hashlib.sha256()
    with f.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()
def require(ok, msg):
    if not ok:
        raise SystemExit(str(msg))
def variables(dest):
    return {'@PROJECT@':dest, '@STUDIO@':ROOT/'.local/work', '@SESSION@':ROOT/'.local',
            '@HOME@':Path.home(), '@COLLECTIONS@':Path.home()/'Downloads',
            '@TOOLCHAIN@':Path(os.environ.get('ND_TOOLCHAIN',str(ROOT/'.local/toolchain')))}
def expand(dest, current=False):
    require(not dest.exists() and not dest.is_symlink(), f'{dest} already exists. Supply a fresh --dest.')
    require(not dest.is_relative_to(ROOT/'pipeline') and not dest.is_relative_to(ROOT/'clients'), 'Choose a separate workspace.')
    mapping = variables(dest)
    for path in mapping.values():
        require(not any(c in str(path) for c in ("'",'"',chr(10),chr(13),chr(92),'$','`')), 'Choose a path without shell metacharacters.')
    dest.mkdir(parents=True)
    for name, src in [('clients','clients'),('telegram-ios-master','clients/ios'),('tmessages-beta-private','clients/android')]:
        (dest/name).symlink_to(ROOT/src, target_is_directory=True)
    def copy(src, target):
        s=Path(src)
        if s.suffix in TEXT or s.name in ('ffprobe','ringfn'):
            b=s.read_bytes()
            for key, path in mapping.items():
                b=b.replace(key.encode(),os.fsencode(path))
            Path(target).write_bytes(b)
            shutil.copymode(src,target)
        else:
            shutil.copyfile(src,target)
        return target
    shutil.copytree(ROOT/'pipeline',dest/'pipeline',symlinks=True,copy_function=copy,
                    ignore=shutil.ignore_patterns('.venv','__pycache__','.DS_Store','*.pyc'))
    # The native star animation loader resolves this path relative to the
    # profile's parent. It is implicit in the client, absent from the JSON.
    src = dest/'pipeline/clips/profile_badge/star_flight.json'
    target = dest/'pipeline/review5-ios/clips/profile_badge/star_flight.json'
    shutil.copyfile(src, target)
    venv=ROOT/'.local/venv'
    if venv.exists() or sys.prefix!=sys.base_prefix:
        (dest/'pipeline/.venv').symlink_to(venv if venv.exists() else Path(sys.prefix),target_is_directory=True)
    exe=shutil.which('ffmpeg')
    if not exe:
        try:
            import imageio_ffmpeg
            exe=imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError: pass
    if exe:
        (dest/'pipeline/bin/ffmpeg').symlink_to(exe)
    if current:
        sys.path.insert(0, str(ROOT / 'pipeline'))
        try:
            from current.compose import apply
            counts = apply(dest)
            for key in sorted(counts):
                print(key, counts[key], 'emoji packs')
        finally:
            sys.path.pop(0)
    return dest
def names(o):
    if isinstance(o,dict):
        for k,v in o.items():
            if k.startswith('_') or k in ('note','notes','comment','seeds','name','siteName','title','target'): continue
            yield from names(v)
    elif isinstance(o,list):
        for x in o: yield from names(x)
    elif isinstance(o,str) and 1<len(o)<500 and '://' not in o and chr(10) not in o:
        if Path(o).suffix.lower() in MEDIA or o.startswith('/'):yield o
def verify(dest):
    p=dest/'pipeline'
    a=p/'review5-android'
    i=p/'review5-ios'
    flight = i/'clips/profile_badge/star_flight.json'
    require(flight.is_file() and sha(flight)==sha(p/'clips/profile_badge/star_flight.json'),flight)
    refs=json.loads((i/'audit/refs.json').read_text())
    keys={k.split('/')[1] for k in refs}
    require(len(keys)==32 and len(refs)==64, 'Incomplete feature set')
    sub=json.loads((i/'takes.json').read_text())
    require(len(sub)==35 and {x.split('/')[0] for x in sub}==keys,'Missing iOS profile')
    require({d.name for d in (a/'clips').iterdir() if d.is_dir()}==keys,'Missing Android profiles')
    tests=[]
    for tag,v in sub.items():
        d=i/v['dir']
        tests.extend([d/'profile.json',d/'script.json'])
        for option, value in v.get('options',{}).items():
            src=dest/value
            require(src.exists(),src)
            if option=='qr-assets':
                tests.append(src/'qr-studio.json')
    for key in sorted(keys):
        d=a/'clips'/key
        profiles=list(d.glob('profile*.json'))
        require(profiles,d)
        tests.extend(profiles)
        tests.extend(d.glob('script*.json'))
        tests.extend(d.rglob('qr-studio.json'))
    files=set()
    missing=[]
    queue=[(f,f.parent) for f in tests]
    checked=set()
    for f,base in queue:
        if (f,base) in checked: continue
        checked.add((f,base))
        require(f.is_file(),f)
        for path in names(json.loads(f.read_text())):
            candidate=base/path
            if not candidate.exists():
                missing.append((str(f.relative_to(dest)),path.replace(str(dest),'…')))
            else:
                files.add(candidate.resolve())
                # The clients resolve nested manifest paths against the profile directory.
                if candidate.suffix=='.json' and not candidate.name.startswith('script'):
                    queue.append((candidate,base))
    if missing:
        for x in sorted(set(missing))[:30]:print(*x,sep=' -> ')
        raise SystemExit(f'{len(missing)} unresolved file references')
    require(all(p.exists() for p in (dest/'pipeline').rglob('*') if p.is_symlink()),'Broken asset link')
    print(f'OK · {len(refs)} references · {len(checked)} profiles, scripts and packs · {len(files)} resolved inputs')
def verify_hashes():
    rows=json.loads((ROOT/'docs/assets.json').read_text())
    for name, v in rows.items():
        f=ROOT/name
        require(f.is_file() and f.stat().st_size==v['bytes'] and sha(f)==v['sha256'],name)
    print(f'OK · {len(rows)} asset paths · {len(set(r["sha256"] for r in rows.values()))} distinct hashes')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dest',type=Path,default=ROOT/'.local/project')
    ap.add_argument('--check',action='store_true',help='Verify in a temporary directory and leave the checkout clean')
    ap.add_argument('--hashes',action='store_true',help='Check asset manifest before opening profiles')
    ap.add_argument('--current', action='store_true', help='Use updated clients with simplified stories and full emoji pickers')
    opts=ap.parse_args()
    if opts.current and opts.dest == ROOT/'.local/project':
        opts.dest = ROOT/'.local/current'
    if opts.hashes: verify_hashes()
    if opts.check:
        with tempfile.TemporaryDirectory(prefix='demo-') as q:verify(expand(Path(q)/'project',opts.current))
    else:
        path=expand(opts.dest.expanduser().resolve(),opts.current)
        verify(path)
        print(path)

"""Generate each native input without launching devices and compare it to English."""
from collections import Counter
from contextlib import redirect_stdout
from functools import lru_cache
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT / '.local/locale14'
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / 'ios'), str(HERE.parent / 'android')]
from ai_labels import short_labels
from personas import scene_names
from scene_spec import POLISH, SCENE, android_scale
from native import prepare, BASE
import stage
from android.bootstrap import restore_inputs


def read(file):
    return json.loads(file.read_text())


def roles(value, key=()):
    if isinstance(value, list):
        for i, child in enumerate(value):
            yield from roles(child, key+(i,))
    elif isinstance(value, dict):
        if value.get('firstName'):
            yield key, (value['firstName']+' '+(value.get('lastName') or '')).strip()
        for k, child in value.items():
            if isinstance(child, (dict, list)):
                yield from roles(child, key+(k,))


@lru_cache(maxsize=20)
def dictionary(code):
    return {**read(WORK/'ui/translations'/(code+'.json')), **read(WORK/'extra'/(code+'.json'))}


def phrases(data, loc=()):
    # The source-language dialogue of the chat translation example is intentional.
    # Inline custom emoji and the original asset names also stay untouched.
    if isinstance(data, list):
        for i, child in enumerate(data):
            yield from phrases(child, loc+(i,))
    elif isinstance(data, dict):
        for key, child in data.items():
            if key in ('translations','assets','customEmoji','chatThemes','languageFile'):
                continue
            if isinstance(child, str) and len(child)>11 and key in (
                'draft','title','text','caption','message','body','bio','answer','label','reply','question'
            ):
                yield loc+(key,), child
            elif isinstance(child, (list,dict)):
                yield from phrases(child, loc+(key,))


def timing(doc):
    return [doc['region'], doc['duration'],
            [(b.get('action'), b.get('name'), round(60*b['t'], 2),
              round(60*b.get('duration', 0), 2)) for b in doc['beats'] if b.get('name')!='logGeometry']]


def inspect(catalog, code, key, profile, script, counter, mismatches, scratch):
    data = [read(profile), read(script)]
    # The localized Teleport page lives in the temporary take folder.
    # Include its contents below and normalize just the disposable directory.
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True)
    raw = raw.replace(scratch, '@take').replace(str(ROOT), '@root')
    if re.search(r'/(?:Users|home|Volumes)/', raw):
        raise ValueError(f'Foreign path in {key} ({code})')
    if key[1]=='ai_compose':
        styles = data[0]['aiEditor']['aiStyles']
        order = tuple(item['tone'] for item in styles)
        titles = tuple(item['title'] for item in styles)
        if order!=('formal','short','tribal','zen','biblical','corp') or len(set(titles))!=6 or not all(titles):
            raise ValueError(f'Invalid AI style row in {key} ({code})')
        short_labels(data[0], code)
        if titles!=tuple(item['title'] for item in styles):
            mismatches.append((key, code, 'missing compact AI style names'))
        if catalog.setdefault(('ai style row', code), titles)!=titles:
            mismatches.append((key, code, 'AI style names differ between clients'))
    cast = dict(roles(data[0]))
    timer = timing(data[1])
    lines = dict(phrases(data))
    if code=='en':
        catalog[key] = (cast, timer, lines)
    else:
        original, expected, source = catalog[key]
        if key[1] in POLISH and expected!=timer:
            mismatches.append((key, code, 'timeline'))
        table = scene_names(code, key[1])
        tr = dictionary(code)
        for loc, text in source.items():
            if tr.get(text,text)==text or loc not in lines:
                continue
            counter['translated phrases'] += 1
            if lines[loc]==text:
                mismatches.append((key, code, 'source phrase left unchanged', loc, text[:72]))
        for loc, old in original.items():
            if old not in table:
                continue
            counter['names'] += 1
            if table[old]!=cast.get(loc):
                mismatches.append((key, code, old, table[old], cast.get(loc)))
    counter[key[0]] += 1
    digest = sha256(raw.encode())
    for rel in ('teleport-ios.html','website/teleport.html','website/teleport-night.html',
                'article-review.md','article.md','markdown/workout.md'):
        file = profile.parent/rel
        if file.is_file():
            digest.update(sha256(file.read_bytes()).digest())
    return digest.digest()


def main():
    langs = [lang['code'] for lang in read(WORK/'ui/languages.json')['languages']]
    if len(langs)!=20 or langs[0]!='en' or len(SCENE)!=32:
        raise ValueError('Expected 20 languages and 32 scenes')
    restore_inputs()
    takes = sorted(read(BASE/'takes.json'))
    if set(stage.NAMES)!=set(SCENE) or {key.split('/')[0] for key in takes}!=set(SCENE):
        raise ValueError('Incomplete scene catalog')
    catalogs, mismatches, counts = {}, [], Counter()
    for code in langs:
        hasher = sha256((WORK/'ui/ios'/(code+'.strings')).read_bytes())
        for platform in ('ios','android'):
            hasher.update(sha256((WORK/'ui/post'/platform/(code+'.json')).read_bytes()).digest())
        with TemporaryDirectory(dir=WORK) as td:
            for key in takes:
                with redirect_stdout(StringIO()):
                    dst, strings, _ = prepare(code, key, Path(td))
                if strings.name!=code+'.strings' or not strings.is_file():
                    raise ValueError('Missing iOS strings for '+code)
                if strings.parent == dst / 'ui':
                    hasher.update(sha256(strings.read_bytes()).digest())
                signature = inspect(catalogs, code, ('ios', key.split('/')[0], key),
                                    dst/'profile.json', dst/'script.json', counts, mismatches, td)
                hasher.update(signature)
            validated = set()
            for name in sorted(SCENE):
                target = Path(td)/'android'/name
                with redirect_stdout(StringIO()):
                    stage.stage(target, code, name, android_scale(name, code))
                pack = target/'lang.xml'
                digest = sha256(pack.read_bytes()).digest()
                if digest not in validated:
                    if ElementTree.parse(pack).getroot().tag!='resources':
                        raise ValueError('Missing UI for '+code+'/'+name)
                    validated.add(digest)
                hasher.update(digest)
                for variant, file in stage.profiles(name).items():
                    doc = read(target/file)
                    signature = inspect(catalogs, code, ('android', name, variant),
                                        target/file, target/doc['script'], counts, mismatches, td)
                    hasher.update(signature)
        print(code,hasher.hexdigest(), flush=True)
    if counts['ios']!=len(takes)*len(langs) or counts['android']!=sum(len(stage.profiles(s)) for s in SCENE)*len(langs):
        raise ValueError('Missing native profiles')
    print('Profile counts',dict(counts),'differences',len(mismatches))
    for item in mismatches[:12]:print(item)
    if mismatches:raise ValueError('Review the localized profile differences above')


if __name__=='__main__':
    main()

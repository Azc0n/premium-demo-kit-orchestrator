"""Generate both platforms' demo JSON for the two new languages using original source keys."""
import sys, json, shutil, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'.local/locale14'
UI=WORK/'ui'
sys.path.insert(0,str(ROOT/'pipeline/tools'))
import generate_l10n as gen
def load(p):return json.loads(p.read_text())
def build():
    gen.PACKS_DIR=str(UI)
    gen.CLIPS_DIR=str(ROOT/'pipeline/clips')
    index=load(UI/'languages.json')['languages']
    ui_map=load(UI/'ui_targets_map.json')['targets']
    keys=set(load(UI/'catalog.en.json')['entries'])
    out=WORK/'l10n'
    for lang in ['be','he']:
        tr=HERE/('ui/translations' if lang=='he' else 'translations')/f'{lang}.json'
        rows=load(tr)
        if set(rows)!=keys|{'__ai_fix_pairs__'} or not all(rows.values()):raise ValueError(lang)
        shutil.copyfile(tr,UI/'translations'/tr.name)
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            gen.OUT_ROOT=tmp
            gen.generate_for_lang(next(l for l in index if l['code']==lang),gen.ACTIVE_FEATURES,ui_map)
            base=Path(tmp)/lang
            for f in gen.ACTIVE_FEATURES:
                if not (base/f).is_dir() or not list((base/f).glob('profile*.json')):raise ValueError(f)
            for file in base.rglob('*.json'):load(file)
            shutil.copytree(base,out/lang,dirs_exist_ok=True)
            print(lang,len(keys),len(gen.ACTIVE_FEATURES),'features',len(list(base.rglob('*.json'))),'JSON files')
if __name__=='__main__':build()

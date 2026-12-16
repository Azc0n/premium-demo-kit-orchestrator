"""Archive complete, pre-persona takes before any replacements."""
from native import *
from batch import langs
import os,shutil,time,uuid

def preserve(src,dst,copy=False):
    if not src.is_file() or src.is_symlink() or dst.exists():return 0
    dst.parent.mkdir(exist_ok=True,parents=True)
    temp=dst.with_suffix('.'+uuid.uuid4().hex+'.part')
    try:
        if copy:shutil.copyfile(src,temp)
        else:os.link(src,temp)
        temp.replace(dst)
        return 1
    except FileNotFoundError:
        temp.unlink(missing_ok=True);return 0

def snapshot(tag='before-personas',codes=None):
    base=I/'retained'/tag
    amount=0
    for code in codes or langs:
        for folder in ['masters','finished','raw','prep']:
            path=I/folder/code
            for src in path.rglob('*'):
                if src.is_symlink() or not src.is_file():continue
                if folder in ('masters','finished') and (src.suffix not in ('.mp4','.json') or src.stem not in read(P/'passes.json')):continue
                if folder=='prep' and src.name not in ('profile.json','script.json','teleport-ios.html'):continue
                if folder=='raw' and not (src.parent/'ok.json').is_file():continue
                amount+=preserve(src,base/src.relative_to(I),src.suffix not in ('.mp4',))
        path=I.parent/'graded/ios'/code
        for src in path.glob('*'):
            if src.suffix not in ('.mp4','.json'):continue
            amount+=preserve(src,base/'graded'/code/src.name,src.suffix!='.mp4')
    print('Retained',amount,base,flush=True)

if __name__=='__main__':snapshot()

"""Assemble the English reel, pair gallery and local frame review."""
from showcase import P,D,dest,previous,NAMES,HERO,spec,compile_all
from build import read,save,clone,sha,build
from pathlib import Path
import json,sys,argparse
import cv2 as cv
CHANGES={
    'iOS': 'animated_userpics more_upload quick_replies wallpapers gifts no_ads'.split(),
    'Android': 'wallpapers gifts pm_noforwards todo no_ads folder_tags faster_download translations'.split()
}
def select():
    for track,(_,_,digest) in spec.items():
        plat,k=track.split('/')
        fn=track+'.mp4'
        if k in CHANGES[plat]:continue
        if sha(previous/fn)!=digest:raise ValueError('Invalid source '+fn)
        clone(previous/fn,dest/fn)
def get_touches():
    touches=read(P.parent/'review9/review/touches.json')
    new={}
    for group in ['ios','android','material']:
        new.update(read(D/group/'taps.json'))
    for fn in ('iOS/gifts.mp4','Android/gifts.mp4','Android/faster_download.mp4'):
        new[fn]=dict(touches[fn],sha256=sha(dest/fn))
    assert set(new)=={p+'/'+k+'.mp4' for p in CHANGES for k in CHANGES[p]}
    touches.update(new)
    save(P/'review/touches.json',touches)
def main():
    select()
    if '--partial' in sys.argv:
        compile_all(False)
        return
    out=Path(sys.argv[1]).resolve()
    if '--update-touches' in sys.argv:get_touches()
    build(argparse.Namespace(source=dest,previous=previous,touches=P/'review/touches.json',out=out,preview=False))
    data=read(out/'clips.json')
    assert data['counts']['revised']==14
    records=[]
    for i,s in enumerate(data['shows']):
        k=s['id']
        sec=round(s['tracks']['iOS']['new']['frames']/60,1)
        delta=[]
        for p,t in s['tracks'].items():
            assert t['new']['frames']==spec[p+'/'+k][1]
            pic=out/'.posters'/p/(k+'.jpg')
            if t['new']['sha256']==t['ninth']['sha256']:
                clone(previous/'.posters'/p/(k+'.jpg'),pic)
            else:
                delta.append(p)
                pic.parent.mkdir(exist_ok=True,parents=True)
                cap=cv.VideoCapture(str(out/t['new']['file']),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
                cap.set(1,{'gifts':449,'animated_userpics':278}.get(k,HERO[i]))
                ok,f=cap.read()
                assert ok
                assert cv.imwrite(str(pic),cv.resize(f,(480,720),interpolation=cv.INTER_AREA),[cv.IMWRITE_JPEG_QUALITY,93])
                cap.release()
        records.append([k,NAMES[k],s['title'],f'{sec:g}'.replace('.',',')+' с',' · '.join(delta)])
    assert sum(bool(r[-1]) for r in records)==11
    html=(P/'review/gallery.html').read_text().replace('/*ALL*/',json.dumps(records,ensure_ascii=False))
    (out/'gallery.html').write_text(html)
    compile_all()
    for rel in ['Review-10-English.mp4','Review-10-Changes.mp4']:clone(D/rel,out/rel)
    (out/'README.md').write_text("""# Telegram Premium · Review 10

[Только изменения](Review-10-Changes.mp4) · [Все 32 пары](Review-10-English.mp4) · [Галерея](gallery.html) · [Покадровое сравнение](index.html)

В двух папках iOS и Android находятся 64 отдельных ролика на английском языке. Размер кадра 780 × 1170, частота 60 кадров/с. Обновлены 14 роликов. В коротком показе для каждой изменённой функции есть обе платформы. Номер вверху соответствует позиции в полном показе.

В плеере выберите «Только с изменениями», чтобы посмотреть 11 функций. Можно переключаться между сравнением двух платформ, предыдущей версией и ручным эталоном. Для покадрового просмотра используйте стрелки влево и вправо. Если переносите подборку, скопируйте всю папку, включая скрытые каталоги .posters и .compare.
""")
if __name__=='__main__':main()

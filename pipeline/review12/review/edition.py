"""Assemble Review 12 from new device edits and the verified Review 11 set."""
from pathlib import Path
import os,sys,json,subprocess,shutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
D=ROOT/'.local/create12'
ELEVEN=Path(os.environ.get('REVIEW11_HOME',ROOT.parent/'TG Premium Paywall Demo/Review-11')).resolve()
# Reuse the existing 1656 × 1360 split player and per-pair VideoToolbox encoder.
os.environ.update(REVIEW10_TEMP=str(D),REVIEW9_HOME=str(ELEVEN))
TEMPLATE=HERE.parents[1]/'review10/review'
sys.path.insert(0,str(TEMPLATE))
from build import read,sha,clone,save,NOTES,read_json_probe
from showcase import NAMES,HERO,dest,spec,compile_all,verify,base,data
import cv2 as cv

CHANGES={
    'iOS':'profile_badge animated_emoji faster_download advanced_chat_management gifts no_ads'.split(),
    'Android':'profile_badge animated_emoji faster_download advanced_chat_management gifts no_ads translations'.split()
}
NEW={p+'/'+k+'.mp4' for p in CHANGES for k in CHANGES[p]}
UPDATED={k for group in CHANGES.values() for k in group}
assert data['edition']==11 and len(NEW)==13 and len(UPDATED)==7

def prepare():
    for name,(_,_,expected) in spec.items():
        fn=name+'.mp4'
        if fn in NEW:continue
        if sha(ELEVEN/fn)!=expected:raise ValueError(fn)
        clone(ELEVEN/fn,dest/fn)
    compile_all(False)

if __name__=='__main__' and '--pairs' in sys.argv:
    prepare()
    sys.exit(0)

def touches():
    tracked=read(HERE.parents[1]/'review11/review/touches.json')
    # Same controls and gesture events. Validate against the prior
    # manifest before signing the updated scene with its new digest.
    for fn,item in tracked.items():
        assert item['sha256']==spec[fn[:-4]][2]
        digest=sha(dest/fn)
        if (digest!=item['sha256'])!=(fn in NEW):
            raise ValueError('Unexpected change set for '+fn)
        item['sha256']=digest
    return tracked

def assemble(out,short):
    header=[';FFMETADATA1','title=Telegram Premium · Review 12','artist=Telegram Premium']
    files=[]
    pos=0
    for key,title in NAMES.items():
        if short and key not in UPDATED:continue
        frames=spec['iOS/'+key][1]
        assert frames==spec['Android/'+key][1]
        files.append("file '"+key+".mp4'")
        header+=['[CHAPTER]','TIMEBASE=1/60','START='+str(pos),'END='+str(pos+frames),'title='+title]
        pos+=frames
    assert pos==(3535 if short else 19437)
    (base/'order.txt').write_text('\n'.join(files)+'\n')
    (base/'meta.txt').write_text('\n'.join(header)+'\n')
    path=out/('Review-12-Changes.mp4' if short else 'Review-12-English.mp4')
    tmp=path.with_suffix('.writing.mp4')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','1','-i',base/'order.txt',
          '-i',base/'meta.txt','-map','0:v:0','-map_metadata','1','-map_chapters','1','-c:v','copy',
          '-bsf:v','setts=pts=N*1000:dts=N*1000:duration=1000:time_base=1/60000',
          '-video_track_timescale','60000','-movflags','+faststart',tmp],check=True)
    verify(tmp,pos)
    tmp.replace(path)
    print(path.name,len(files),pos)

def finalize(out):
    if out in (ELEVEN,dest) or ELEVEN in out.parents:raise ValueError('Separate review directory required')
    out.mkdir(parents=True,exist_ok=True)
    tracked=touches()
    entries=[]
    probe=shutil.which('ffprobe') or ROOT/'.local/current/pipeline/bin/ffprobe'
    shows=data['shows']
    assert [s['id'] for s in shows]==list(NAMES)
    counts={'new':0,'manual':0,'eleventh':0}
    revised=set()
    posterFrames={'gifts':519,'animated_emoji':94,'faster_download':231,'no_ads':141,'profile_badge':43,
                  'advanced_chat_management':126,'translations':169}
    descriptions={
        'gifts':'После улучшения папаха Highland King №2893 появляется в статусе профиля.',
        'no_ads':'Утка ловит рекламную карточку клювом и съедает её.',
        'profile_badge':'Звезда переходит из шапки чата в список и возвращается к имени.',
        'animated_emoji':'Объёмный смайлик указывает, где открыть наборы эмодзи.',
        'faster_download':'Прогресс загрузки архива, документа и видео. Цифры прокручиваются независимо.',
        'advanced_chat_management':'Перенос вкладки со всеми чатами и настройка архива.',
        'translations':'Перевод канала и чата с выбором языка.'}
    for i,show in enumerate(shows):
        key=show['id']
        if key in descriptions:show['note']=descriptions[key]
        delta=[]
        for platform,tracks in show['tracks'].items():
            fn=platform+'/'+key+'.mp4'
            assert tracked[fn]['sha256']==sha(dest/fn)
            old=tracks.pop('new')
            tracks.pop('tenth')
            meta=read_json_probe(probe,dest/fn)
            n=int(meta['nb_frames'])
            assert n==old['frames'] and abs(float(meta['duration'])-n/60)<.001
            for tap in tracked[fn]['taps']:
                assert 0<=tap['frame']<n and 0<=tap['x']<780 and 0<=tap['y']<1170
            tracks['eleventh']=dict(old,file='.compare/v11/'+fn)
            tracks['new']=dict(old,**tracked[fn])
            for label,t in tracks.items():
                path=dest/fn if label=='new' else ELEVEN/fn if label=='eleventh' else ELEVEN/t['file']
                if sha(path)!=t['sha256']:raise ValueError(path)
                clone(path,out/t['file'])
                if label in counts:counts[label]+=t['frames']
            pic=Path('.posters')/platform/(key+'.jpg')
            if tracks['new']['sha256']==old['sha256']:
                clone(ELEVEN/pic,out/pic)
            else:
                revised.add(fn)
                delta.append(platform)
                (out/pic).parent.mkdir(parents=True,exist_ok=True)
                cap=cv.VideoCapture(str(out/fn),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
                idx=posterFrames.get(key,HERO[i])
                if key=='gifts' and platform=='Android':idx=514
                if key=='profile_badge' and platform=='Android':idx=154
                cap.set(1,idx)
                ok,frame=cap.read()
                assert ok and cv.imwrite(str(out/pic),cv.resize(frame,(480,720),interpolation=cv.INTER_AREA),[cv.IMWRITE_JPEG_QUALITY,94])
                cap.release()
        entries.append([key,NAMES[key],show['title'],f'{round(n/60,1):g}'.replace('.',',')+' с',' · '.join(delta)])
    assert revised==NEW and counts['new']==counts['eleventh']==38874
    identical=sorted(set(tracked)-revised)
    assert len(identical)==51
    data.update(edition=12,durationFrames=counts,counts=dict(revised=len(revised),identical=identical))
    save(out/'clips.json',data)
    save(HERE/'touches.json',tracked)
    player=(TEMPLATE/'index.html').read_text().replace('Review 10','Review 12').replace('ninth','eleventh')
    player=player.replace('Версия 9','Версия 11').replace('title.slice(-1)',"title.split(' ').pop()")
    player=player.replace("s.id==='more_upload'","s.id==='profile_badge'")
    (out/'index.html').write_text(player.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')))
    gallery=(TEMPLATE/'gallery.html').read_text().replace('Review-10-','Review-12-').replace('Review 10','Review 12')
    gallery=gallery.replace('1:47','0:59').replace("byId('only').onchange=paint","""byId('only').checked=location.hash==='#updated'
byId('only').onchange=()=>{paint();history.replaceState(null,'',byId('only').checked?'#updated':'#all')}""")
    (out/'gallery.html').write_text(gallery.replace('/*ALL*/',json.dumps(entries,ensure_ascii=False)))
    for short in (True,False):assemble(out,short)
    (out/'README.md').write_text("""# Telegram Premium · Review 12

[Изменения · 0:59](Review-12-Changes.mp4) · [Полный показ · 5:24](Review-12-English.mp4) · [Галерея](gallery.html) · [Покадровое сравнение](index.html)

В папках iOS и Android лежат 64 английских ролика размером 780 × 1170, 60 кадров/с. Обновлены 6 роликов iOS и 7 Android. В короткой подборке 7 функций показаны на обеих платформах. Сохранены номера глав из полного показа.

В плеере можно выбрать версию 11 или ручной эталон и переключаться между iOS и Android. Для расписания также доступна версия 4. Используйте стрелки влево и вправо для перехода на один кадр. При копировании сохраняйте папку целиком вместе со скрытыми каталогами .posters и .compare.
""")
    print('Verified selection',len(tracked),len(revised),len(UPDATED))

if __name__=='__main__':
    prepare()
    finalize(Path(sys.argv[1]).resolve())

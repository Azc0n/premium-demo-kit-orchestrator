"""Assemble Review 13 from new device edits and the verified Review 12 set."""
from pathlib import Path
import os,sys,json,subprocess,shutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
D=ROOT/'.local/create13'
TWELVE=Path(os.environ.get('REVIEW12_HOME',ROOT.parent/'TG Premium Paywall Demo/Review-12')).resolve()
# Reuse the existing 1656 × 1360 split player and per-pair VideoToolbox encoder.
os.environ.update(REVIEW10_TEMP=str(D),REVIEW9_HOME=str(TWELVE))
TEMPLATE=HERE.parents[1]/'review10/review'
sys.path.insert(0,str(TEMPLATE))
from build import read,sha,clone,save,NOTES,read_json_probe
from showcase import NAMES,HERO,dest,spec,compile_all,verify,base,data
import cv2 as cv

PAIR='animated_emoji effects emoji_status faster_download gifts no_ads peer_colors pm_noforwards wallpapers'.split()
FEATURES={'iOS':PAIR+'animated_userpics more_upload rich_formatting'.split(),
          'Android':PAIR+'last_seen todo translations voice_to_text'.split()}
UPDATED=set(FEATURES['Android']+FEATURES['iOS'])
sys.path.insert(0,str(HERE.parent))
import camera
CHANGES={'iOS':FEATURES['iOS'],'Android':sorted(camera.TOP|set(FEATURES['Android']))}
NEW={p+'/'+k+'.mp4' for p in CHANGES for k in CHANGES[p]}
EDITED={p+'/'+k+'.mp4' for p in FEATURES for k in FEATURES[p]}
assert data['edition']==12 and len(NEW)==43 and len(UPDATED)==16
SHORT=sum(spec['iOS/'+k][1] for k in UPDATED)
assert len(EDITED)==25

def prepare():
    for name,(_,_,expected) in spec.items():
        fn=name+'.mp4'
        if name.startswith('Android/') and name.split('/')[1] in camera.TOP:continue
        if fn in EDITED:
            src=D/'edits'/fn
            if src.exists():clone(src,dest/fn)
        else:
            if sha(TWELVE/fn)!=expected:raise ValueError(fn)
            clone(TWELVE/fn,dest/fn)
    compile_all(False)

if __name__=='__main__' and '--pairs' in sys.argv:
    prepare()
    sys.exit(0)

def touches():
    tracked=read(HERE.parents[1]/'review12/review/touches.json')
    updates={}
    for key in ('motion','gifts','status','colors','glass','sharing'):
        source=D/key/'taps.json'
        if source.is_file():
            for fn,take in read(source).items():
                if fn not in EDITED or fn in updates:raise ValueError(fn)
                assert sha(D/'edits'/fn)==take['sha256'],fn
                updates[fn]=take['taps']
    for fn,item in tracked.items():
        assert item['sha256']==spec[fn[:-4]][2]
        if fn in updates:item['taps']=updates[fn]
        if fn.startswith('Android/') and Path(fn).stem in camera.TOP:
            key=Path(fn).stem
            import hashlib
            token=hashlib.sha256(camera.source(key).read_bytes()+Path(camera.__file__).read_bytes()).hexdigest()
            assert (D/'camera'/(key+'.sha256')).read_text()==token,fn
        digest=sha(dest/fn)
        if (digest!=item['sha256'])!=(fn in NEW):
            raise ValueError('Unexpected change set for '+fn)
        item['sha256']=digest
    return tracked

def assemble(out,short):
    header=[';FFMETADATA1','title=Telegram Premium · Review 13','artist=Telegram Premium']
    files=[]
    pos=0
    for key,title in NAMES.items():
        if short and key not in UPDATED:continue
        frames=spec['iOS/'+key][1]
        assert frames==spec['Android/'+key][1]
        files.append("file '"+key+".mp4'")
        header+=['[CHAPTER]','TIMEBASE=1/60','START='+str(pos),'END='+str(pos+frames),'title='+title]
        pos+=frames
    assert pos==(SHORT if short else 19437)
    (base/'order.txt').write_text('\n'.join(files)+'\n')
    (base/'meta.txt').write_text('\n'.join(header)+'\n')
    path=out/('Review-13-Changes.mp4' if short else 'Review-13-English.mp4')
    tmp=path.with_suffix('.writing.mp4')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','1','-i',base/'order.txt',
          '-i',base/'meta.txt','-map','0:v:0','-map_metadata','1','-map_chapters','1','-c:v','copy',
          '-bsf:v','setts=pts=N*1000:dts=N*1000:duration=1000:time_base=1/60000',
          '-video_track_timescale','60000','-movflags','+faststart',tmp],check=True)
    verify(tmp,pos)
    tmp.replace(path)
    print(path.name,len(files),pos)

def finalize(out):
    if out in (TWELVE,dest) or TWELVE in out.parents:raise ValueError('Separate review directory required')
    out.mkdir(parents=True,exist_ok=True)
    tracked=touches()
    entries=[]
    probe=shutil.which('ffprobe') or ROOT/'.local/current/pipeline/bin/ffprobe'
    shows=data['shows']
    assert [s['id'] for s in shows]==list(NAMES)
    counts={'new':0,'manual':0,'twelfth':0}
    revised=set()
    posterFrames={'gifts':519,'animated_emoji':94,'faster_download':231,'no_ads':141,'profile_badge':43,'peer_colors':284,'effects':125,'todo':119,
                  'advanced_chat_management':126,'translations':169,'pm_noforwards':346,'last_seen':346}
    descriptions={
        'gifts':'После улучшения папаха Highland King №2893 появляется в статусе профиля.',
        'no_ads':'Утка ловит рекламную карточку клювом и съедает её.',
        'profile_badge':'Звезда переходит из шапки чата в список и возвращается к имени.',
        'animated_emoji':'Лягушонок с тортом из Froggo in Love летит из пикера в сообщение.',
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
            tracks.pop('eleventh')
            meta=read_json_probe(probe,dest/fn)
            n=int(meta['nb_frames'])
            assert n==old['frames'] and abs(float(meta['duration'])-n/60)<.001
            for tap in tracked[fn]['taps']:
                assert 0<=tap['frame']<n and 0<=tap['x']<780 and 0<=tap['y']<1170
            tracks['twelfth']=dict(old,file='.compare/v12/'+fn)
            tracks['new']=dict(old,**tracked[fn])
            for label,t in tracks.items():
                path=dest/fn if label=='new' else TWELVE/fn if label=='twelfth' else TWELVE/t['file']
                if sha(path)!=t['sha256']:raise ValueError(path)
                clone(path,out/t['file'])
                if label in counts:counts[label]+=t['frames']
            pic=Path('.posters')/platform/(key+'.jpg')
            if tracks['new']['sha256']==old['sha256']:
                clone(TWELVE/pic,out/pic)
            else:
                revised.add(fn)
                if fn in EDITED:delta.append(platform)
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
    assert revised==NEW and counts['new']==counts['twelfth']==38874
    identical=sorted(set(tracked)-revised)
    assert len(identical)==21
    data["features"]=FEATURES
    data.update(edition=13,durationFrames=counts,counts=dict(revised=len(revised),identical=identical))
    save(out/'clips.json',data)
    save(HERE/'touches.json',tracked)
    player=(TEMPLATE/'index.html').read_text().replace('Review 10','Review 13').replace('ninth','twelfth')
    player=player.replace('Версия 9','Версия 12').replace('title.slice(-1)',"title.split(' ').pop()")
    player=player.replace("s.tracks[key].new.sha256!==s.tracks[key].twelfth.sha256","data.features[key].includes(s.id)")
    player=player.replace("Только с изменениями","Правки сцен").replace(" · Без изменений","")
    player=player.replace("s.id==='more_upload'","s.id==='animated_emoji'")
    (out/'index.html').write_text(player.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')))
    gallery=(TEMPLATE/'gallery.html').read_text().replace('Review-10-','Review-13-').replace('Review 10','Review 13')
    gallery=gallery.replace('Обновлённые','Правки сцен').replace('1:47','3:07').replace("byId('only').onchange=paint","""byId('only').checked=location.hash==='#updated'
byId('only').onchange=()=>{paint();history.replaceState(null,'',byId('only').checked?'#updated':'#all')}""")
    (out/'gallery.html').write_text(gallery.replace('/*ALL*/',json.dumps(entries,ensure_ascii=False)))
    for short in (True,False):assemble(out,short)
    (out/'README.md').write_text("""# Telegram Premium · Review 13

[Изменения · 3:07](Review-13-Changes.mp4) · [Полный показ · 5:24](Review-13-English.mp4) · [Галерея](gallery.html) · [Покадровое сравнение](index.html)

В папках iOS и Android лежат 64 английских ролика размером 780 × 1170, 60 кадров/с. Изменены 12 роликов iOS и 31 Android. Фильтр «Правки сцен» и короткая подборка показывают 16 функций с изменениями сценария, движения или интерфейса. В остальных роликах Android обновлена зона камеры. Камера видна в 29 роликах с верхней частью экрана. Сохранены номера глав из полного показа.

В плеере можно выбрать версию 12 или ручной эталон и переключаться между iOS и Android. Для расписания также доступна версия 4. Используйте стрелки влево и вправо для перехода на один кадр. При копировании сохраняйте папку целиком вместе со скрытыми каталогами .posters и .compare.
""")
    print('Verified selection',len(tracked),len(revised),len(UPDATED))

if __name__=='__main__':
    prepare()
    finalize(Path(sys.argv[1]).resolve())

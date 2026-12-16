"""Assemble a portable local review from the approved simulator renders."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PLATFORMS=('iOS','Android')
NOTES={
    'infinite_reactions':'Две реакции из разных наборов. Выбранная реакция остаётся на месте при появлении второго ряда.',
    'animated_userpics':'Видео продолжается при переходе из списка чатов в переписку и затем в профиль.',
    'profile_badge':'Звезда переходит из заголовка чата к имени в списке и возвращается обратно.',
    'ai_compose':'Редактор сокращает текст, добавляет эмодзи и исправляет ошибки во втором сообщении.',
    'more_upload':'Текст из поля ввода становится подписью к файлу при отправке.',
    'quick_replies':'Команда в поле ввода раскрывает список готовых ответов.',
    'last_seen':'Настройки приватности, время посещения и подсветка времени прочтения в меню сообщения.',
    'effects':'Выбор эффекта и его появление в переписке после отправки сообщения.',
    'wallpapers':'Выбор фотографии, настройка затемнения и установка обоев для двоих.',
    'saved_tags':'Метка с галочкой и фильтрация сообщений в Избранном.',
    'rich_formatting':'Выбор Heading одним нажатием и добавление таблицы в статью.',
    'voice_to_text':'Текст появляется под голосовыми сообщениями собеседника и под собственным ответом.',
    'business_hours':'Расписание в новом профиле пекарни. Для сравнения доступна и четвёртая версия.',
    'peer_colors':'Смена цвета имени и оформления цитат в чате, затем выбор темы профиля.',
    'gifts':'Папаха Highland King, выбор оформления профиля и коллекция на маркете.',
    'emoji_status':'Эмодзи рядом с именем, таймер статуса и статусы участников звонка.',
    'animated_emoji':'В одном сообщении сочетаются эмодзи из разных наборов.',
    'business_location':'Адрес пекарни раскрывается на карте.',
    'business_bots':'Подключение бота к переписке с клиентом и возврат к ручному ответу.',
    'business_intro':'Стартовые экраны нескольких компаний с собственными приветствиями.',
    'business_links':'Ссылка на чат открывает переписку с подготовленным сообщением.',
    'message_privacy':'Настройка цены и отправка сообщений за звёзды.',
    'message_privacy_legacy':'Выбор тех, кто может начать переписку.',
    'pm_noforwards':'Защита переписки и доступные действия с фотографией.',
    'todo':'Создание общего списка дел и отметки о выполнении.',
    'no_ads':'Удаление рекламной карточки из ленты канала.',
    'folder_tags':'Цветные метки показывают, в каких папках находится каждый чат.',
    'advanced_chat_management':'Порядок папок и работа с архивом в списке чатов.',
    'greeting_message':'Автоматическое приветствие в ответ на первое сообщение клиента.',
    'away_message':'Автоматический ответ пекарни в нерабочее время.',
    'faster_download':'Загрузка большого архива, документа и видеоролика.',
    'translations':'Перевод переписки и выбор другого языка.',
}
def read(p):
    return json.loads(Path(p).read_text())
def save(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def clone(src,dest):
    dest.parent.mkdir(exist_ok=True,parents=True)
    temporary=dest.with_suffix('.copying')
    if dest.is_file() and sha(dest)==sha(src):return
    # Keep the deliverable independent of subsequent edits to working files.
    if shutil.which('cp') and subprocess.call(['cp','-c',src,temporary],stderr=subprocess.DEVNULL)==0:
        temporary.replace(dest)
    else:
        shutil.copyfile(src,temporary)
        temporary.replace(dest)
def build(args):
    source,out=args.source.resolve(),args.out.resolve()
    refs=args.previous.resolve()
    nine=read(refs/'clips.json')
    if nine.get('edition')!=9:raise ValueError('Expected Review 9 as previous release')
    by_id={s['id']:s for s in nine['shows']}
    assert len(by_id)==32 and by_id.keys()==NOTES.keys()
    accepted=read(args.touches)
    expected={platform+'/'+k+'.mp4'for k in NOTES for platform in PLATFORMS}
    released={str(f.relative_to(source)) for f in source.glob('*/*.mp4') if f.parent.name in PLATFORMS}
    if not args.preview and released!=expected:
        raise ValueError('Selection mismatch '+str(expected^released))
    if not args.preview and accepted.keys()!=expected:
        raise ValueError('Touch map mismatch '+str(expected^accepted.keys()))
    if source==out:raise ValueError('Use a separate review folder')
    if out.exists() and {str(f.relative_to(out))for f in out.glob('*/*.mp4')}-expected:
        raise ValueError('Unexpected movies in destination')
    out.mkdir(exist_ok=True,parents=True)
    probe=ROOT/'.local/current/pipeline/bin/ffprobe'
    if not probe.is_file():probe=shutil.which('ffprobe')
    def send(track,src,rel):
        if sha(src)!=track['sha256']:raise ValueError('Review hash mismatch '+str(src))
        clone(src,out/rel)
        return dict(track,file=str(rel))
    videos=[];total=0;different=0;unchanged=[]
    for k,note in NOTES.items():
        item=by_id[k]
        title='Расшифровка голосовых сообщений' if k=='voice_to_text' else item['title']
        row=dict(id=k,title=title,note=note,tracks={})
        for platform in PLATFORMS:
            fn=platform+'/'+k+'.mp4'
            if fn not in released or fn not in accepted:continue
            p=source/fn
            previous=item['tracks'][platform]
            info=read_json_probe(probe,p)
            frames=int(info['nb_frames'])
            assert abs(float(info['duration'])-frames/60)<.001
            digest=sha(p)
            if digest==previous['new']['sha256']:unchanged.append(fn)
            else:different+=1
            if not args.preview and accepted[fn]['sha256']!=digest:
                raise ValueError('Check tap coordinates for '+fn)
            taps=accepted[fn]['taps']
            for tap in taps:
                assert 0<=tap['frame']<frames and 0<=tap['x']<780 and 0<=tap['y']<1170,fn
            t=dict(new=send(dict(fps='60/1',frames=frames,seconds=frames/60,
                sha256=digest,taps=taps),p,Path(fn)))
            total+=frames
            t['ninth']=send(previous['new'],refs/fn,Path('.compare/v9')/fn)
            for track in ('manual',):
                if track not in previous:continue
                meta=previous[track]
                src=refs/meta['file']
                t[track]=send(meta,src,Path(meta['file']))
            if k=='business_hours':
                f=ROOT/'.local/Review-4'/fn
                if f.is_file():
                    q=read_json_probe(probe,f)
                    t['fourth']=send(dict(fps='60/1',frames=int(q['nb_frames']),
                        seconds=int(q['nb_frames'])/60,sha256=sha(f),taps=[]),f,Path('.compare/v4')/fn)
            row['tracks'][platform]=t
        if len(row['tracks'])==2:videos.append(row)
    if not args.preview and (len(videos)!=32 or len(set(t['new']['sha256']for s in videos for t in s['tracks'].values()))!=64):
        raise ValueError('Incomplete or duplicate selection')
    data=dict(edition=10,versions=nine['versions'],shows=videos,counts=dict(revised=different,identical=unchanged),
              durationFrames={k:sum(t[k]['frames']for v in videos for t in v['tracks'].values())for k in ('new','ninth','manual')})
    save(out/'clips.json',data)
    html=(HERE/'index.html').read_text()
    (out/'index.html').write_text(html.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')))
    print(len(videos),'pairs,',total,'frames,',different,'changed. Identical',unchanged)
def read_json_probe(probe,p):
    cmd=[str(probe),'-v','error','-select_streams','v:0','-show_entries',
         'stream=width,height,nb_frames,r_frame_rate,avg_frame_rate,duration','-of','json',str(p)]
    s=json.loads(subprocess.check_output(cmd))['streams'][0]
    if (s['width'],s['height'],s['avg_frame_rate'])!=(780,1170,'60/1'):
        raise ValueError('Wrong format '+str(p))
    return s
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('source','previous','touches','out'):p.add_argument(arg,type=Path)
    p.add_argument('--preview',action='store_true')
    build(p.parse_args())

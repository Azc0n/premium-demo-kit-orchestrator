from paths import *
base=P/'pipeline/review4-ios'
out=P/'pipeline/review5-ios'
if not out.exists():sp.run(['cp','-cR',base,out],check=True)
data=json.load(open(base/'takes.json'))
audit=json.load(open(V/'selected.json'))
deltas=sorted(k for k in keys if audit['iOS/'+k]['newTake'])
def copy(f,dest):
 dest.parent.mkdir(exist_ok=True,parents=True)
 if dest.exists() and dest.read_bytes()==f.read_bytes():return
 if dest.is_symlink():raise ValueError(str(dest))
 if dest.exists():dest.unlink()
 sp.run(['cp','-c',f,dest],check=True)
resources={v['sha256']:v['source'] for v in json.load(open(W/'assets4/files.json')).values()}
resources.update({hashlib.sha256(p.read_bytes()).hexdigest():str(p) for p in (Path.home()/'Downloads/Backgrounds').glob('*.png')})
for tag,meta in data.items():
 k=tag.partition('/')[0]
 group=out/'clips'/k
 d=out/meta['dir']
 final=audit['iOS/'+k]
 meta.update(finalHash=final['sha'],newSession=final['newTake'],source=str(W/final['source']))
 if k not in deltas:continue
 raw=V/'ios'/k
 meta['original']=str(raw/'take.raw.mp4')
 meta['identified']={}
 for name in ['final_taps.json','timeline.txt','finish.log']:
  if (raw/name).exists():copy(raw/name,group/name)
  elif (group/name).is_file():(group/name).unlink()
 for extra in ['keyboard.png','skye-r5.mp4']:
  ff=V/'scripts'/k/'ios'/extra
  if ff.exists():copy(ff,d/extra)
 for name in ['script.json','autopilot.log' ,'take.json','trimmed.map.json','mapping.json','taps.json']:
  if (raw/name).exists():copy(raw/name,d/name)
  elif (d/name).is_file():(d/name).unlink()
 opt={}
 for flag,where in re.findall(r"'--(qr-assets|strings)', PosixPath\('([^']+)'\)",(raw/'capture.log').read_text().splitlines()[0]):
  u=Path(where)
  if u.is_relative_to(V):
   v=group/u.name
   if not v.exists():sp.run(['cp','-cR',u,v],check=True)
   u=v
  opt[flag]=str(u.relative_to(P))
  assert u.exists()
 meta['options']=opt
 profile=V/'profiles'/k
 def point(x):
  if type(x) is dict:return {n:point(v) for n,v in x.items()}
  if type(x) is list:return [point(v) for v in x]
  if type(x)!=str or not 1<=len(x)<400 or not x.lower().endswith(('.jpg','.jpeg','.png','.webp','.tgs','.webm','.mp4','.json','.gif','.heic','.wav','.m4a','.ogg','.mov')):return x
  src=(profile/x)
  if not src.is_file():
   if ('/' in x or (d/x).is_file()) and not (d/x).is_file():print('CHECK',k,x[:110])
   return x
  real=src.resolve()
  if not real.is_relative_to(P):
   r=group/'extra'/real.name
   if r.exists() and r.read_bytes()!=real.read_bytes():r=r.with_name(hashlib.sha256(real.read_bytes()).hexdigest()[:8]+real.name)
   copy(real,r)
   real=r
  if real.stat().st_size < 5000000:
   sha=hashlib.sha256(real.read_bytes()).hexdigest()
   if sha in resources:meta['identified'][str(real.relative_to(P))]=resources[sha]
  return str(real)
 (d/'profile.json').write_text(json.dumps(point(json.load(open(raw/'profile.json'))),ensure_ascii=False,indent=2))
for k in keys:
 d=V/'edits/iOS'/k
 for f in ('custom.json','done.json','grade.log'):
  if (d/f).is_file():copy(d/f,out/'clips'/k/f)
files=['article6.py','gift_reveal.py','peerfinish.py','tgscheck.py','textfx.py','introhold.py','androidupload.py','last.zsh','dispatch.zsh','master.py','batch.py','polish.py','paid.py','paid_assets.py','profile6.py','badge6.py','cta6.py','acta6.py','replyreset.py','filepager.py','emojipage.py','checklist.py','iosstep.py','cadence.py','panel.py','ziprow.py','flight.py','composer_strip.py','giftrows.py','noads.py','link.py','glass.py','cuts.py','paths.py','phase.py','extend.py','pills.json','flip.json','ringfn','pm-keyboard.png','pm-finish.py','wall-finish.py','inline.py','scan.py','measure.py','compare6.py','peaks.py','hooks.json','baseline.json','capture.py','gallery.py','process_ios.py','finish_stage.py','checkstage.py','selection.py','normalize.py','palettes.py','norm.py','record.sh','OfflineDemoChatDissolve.swift']
for mods in json.load(open(V/'hooks.json')).values():
 files.extend(m.split(':')[0]+'.py' for m in mods)
for file in set(files):
 if (V/file).is_file():copy(V/file,out/'post'/file)
for f in (V/'folds').iterdir():
 if f.suffix in ['.py','.json','.zsh']:copy(f,out/'post/folds'/f.name)
for f in (V/'comparisons').iterdir():
 if f.suffix in ['.tsv','.json']:copy(f,out/'audit/frames'/f.name)
for k in keys:
 for pl in ['iOS','Android']:
  for f in (V/'edits'/pl/k).glob('*.json'):copy(f,out/'post/edits'/pl/k/f.name)
for file in ['refs.json','selected.json','moments.json']:
 copy(V/file,out/'audit'/file)
for file in ['bg/map.json','bg/extra.json']:
 if (V/file).is_file():copy(V/file,out/file)
(out/'takes.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
(out/'replay.py').write_text((base/'replay.py').read_text().replace('Review 4','Review 5'))
(out/'README.md').write_text('''# Telegram Premium для iOS · версия 5

В `clips` лежат сценарии, профили и журнал выбора кадров. Для Last Seen, Message Privacy и Message Privacy Legacy сохранены отдельные состояния экрана. Копии сессий предыдущего выпуска используют те же настройки.

Проверить доступность сценариев можно из этой папки.

```sh
python3 replay.py all --check
```

Пример новой съёмки на симуляторе проекта с собранным Telegram в режиме демо.

```sh
python3 replay.py quick_replies
```

Команда сохраняет новую исходную запись. Для точного повтора нужны прежняя версия приложения, содержимое медиатеки, ресурсы демо и настройки симулятора. Набор ссылается на файлы этого Mac. В `takes.json` записаны пути к исходным захватам, промежуточным файлам и хеш каждого финального видео. Поле `newSession` отмечает новые записи. Имена ресурcов в `identified` означают точное совпадение файла с коллекцией.

Папка `post` хранит монтажные скрипты в помощь разработчику. Они зависят от локальной рабочей папки `'''+str(V)+'''`, окружения из проекта и исходников прошлых захватов. В `audit/selected.json` перечислены все 64 результата, в `audit/moments.json` указаны фрагменты плеера. Индексы в скриптах начинаются с нуля.

Новые съёмки iOS в пятом выпуске

'''+', '.join('`'+k+'`' for k in deltas)+'.\n')
print('new',len(deltas),'takes',len(data))

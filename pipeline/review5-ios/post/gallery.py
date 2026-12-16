from paths import *
stage=V/'stage'
def prepare():
 if not (stage/'.originals').exists():
  stage.mkdir(exist_ok=True)
  sp.run(['cp','-cR',R/'.originals',stage],check=True)
 for pl in ('iOS','Android'):
  (stage/pl).mkdir(exist_ok=True)
  (stage/'.previous'/pl).mkdir(parents=True,exist_ok=True)
  for k in keys:
   f=stage/'.previous'/pl/(k+'.m4v')
   if not f.exists():sp.run(['cp','-c',video(k,pl),f],check=True)
def page():
 html=(R/'index.html').read_text().replace('Версия 4','Версия 5').replace('Версия 3','Версия 4').replace('версией 3','версией 4').replace('.review.v4','.review.v5')
 html=html.replace('Ключевые правки','Фрагменты для сравнения')
 parts=html.split('const moments=')
 older,n=json.JSONDecoder().raw_decode(parts[1])
 new=[]
 def both(k,a,b,text,platform=None):
  for pl in ([platform] if platform else ['iOS','Android']):
   new.append([pl,k,a,b,text])
 both('message_privacy',667,954,'Обе оплаты. Проследите полёт звёзд от кнопки отправки к фотографии.')
 both('message_privacy',413,537,'Цена в поле ввода. Звезда превращается в самолётик, цифры остаются на одной строке.')
 both('business_hours',16,190,'Проследите за пином, разделителем и последней строкой расписания при открытии и закрытии.')
 both('todo',56,143,'Раскрытие панели и посадка верхнего края после нажатия.')
 both('quick_replies',495,595,'Возврат к началу разговора. Следите за первой строкой и стикером у поля ввода.','iOS')
 both('more_upload',150,242,'Переход между галереей и списком файлов над нижней панелью.','iOS')
 both('more_upload',150,242,'Посмотрите, как файлы выезжают справа, пока нижняя панель остаётся под пальцем.','Android')
 both('rich_formatting',211,297,'Выделение заголовка и появление курсива под меню форматирования.','iOS')
 both('rich_formatting',345,433,'От кнопки до таблицы. Следите за текстом у верхнего края лупы.')
 both('gifts',24,103,'Начало прокрутки. Следите за первой строкой под кнопками профиля.','iOS')
 both('pm_noforwards',153,224,'Переход от меню профиля к панели Disable Sharing.','iOS')
 both('pm_noforwards',274,346,'При закрытии панели фокус переходит сразу на чат.','iOS')
 both('saved_tags',340,523,'Один фильтр сменяет другой. Следите за плашкой поиска и положением списка.')
 both('ai_compose',123,249,'Отступ перед последним переносом, фон текста и открытие редактора.')
 both('rich_formatting',680,780,'Из редактора в опубликованное сообщение. Сравните момент смены текста и фотографии.')
 both('last_seen',62,263,'Первая и вторая строки настроек. Сравните момент нажатия с началом движения.')
 both('message_privacy_legacy',364,452,'Тонкие линии экрана при повороте боковой гранью.')
 both('folder_tags',14,176,'По очереди проследите за вкладками и соответствующими метками под названиями чатов.')
 both('business_bots',304,449,'Пауза бота, набор и отправка ответа. Проверьте поле ввода при возврате.')
 both('faster_download',237,307,'Переход от двух загрузок к видео. Сравните скорость по краю сообщения.')
 both('business_links',341,403,'Круг на кнопке и ход страницы при переходе из браузера в чат.')
 both('translations',487,539,'Конец цикла. Посмотрите на сердечко и края панели.','iOS')
 both('greeting_message',30,154,'Высота поля ввода при появлении строк приветствия.')
 both('effects',823,950,'Появление круглого видео и центр эффекта.','iOS')
 both('business_location',12,182,'Касание миниатюры, открытие карты и возвращение в профиль.')
 both('pm_noforwards',384,630,'Положение меню и движение нижнего листа настроек.','iOS')
 for x in older:
  if any(x[:2]==a[:2] and min(x[3],a[3])-max(x[2],a[2])>.66*min(x[3]-x[2],a[3]-a[2]) for a in new):continue
  new.append(x)
 sizes=json.load(open(V/'refs.json'))
 for a in new:
  a[3]=min(a[3],sizes['/'.join(a[:2])][0])
  assert 0<=a[2]<a[3],a
 assert len(set((a[0],a[1])for a in new))==64
 (stage/'index.html').write_text(parts[0]+'const moments='+json.dumps(new,ensure_ascii=False)+parts[1][n:])
 (V/'checkplayer.swift').write_text((W/'four/checks.swift').read_text().replace('clip==94','clip=='+str(len(new))))
 (V/'moments.json').write_text(json.dumps(new,ensure_ascii=False,indent=1))
 print(len(new))
if __name__=='__main__':prepare();page()

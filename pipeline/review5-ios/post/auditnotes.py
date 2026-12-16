from phase import *
import csv
f=P/'pipeline/review5-ios/audit/frames'
rows=list(csv.DictReader(open(f/'summary.tsv'),delimiter='\t'))
assert len(rows)==64
total=0
for row in rows:
 name=row['platform']+'_'+row['feature']+'.tsv'
 assert (f/name).read_bytes()==(V/'comparisons'/name).read_bytes()
 with open(f/name) as t:
  data=list(csv.DictReader(t,delimiter='\t'))
  assert len(data)==int(row['frames']) and all(int(a['frame'])==n+1 for n,a in enumerate(data))
  total+=len(data)
assert total==39654
(f/'README.md').write_text("""# Покадровая проверка · Review 5

В каждом из 64 TSV одна строка на момент времени. Время `seconds` отсчитывается от нуля, номер `frame` от единицы, как в плеере. Выберите нужный ролик в index.html, нажмите G и введите этот номер.

- `ref` обозначает исходный ручной ролик, `base` версию 4, `new` версию 5.
- `luma` показывает среднюю яркость. `contrast` отражает средний модуль лапласиана, чувствительный к чётким границам букв и иконок.
- `motion` показывает среднее абсолютное изменение яркости с предыдущего кадра.
- `dx` и `dy` описывают среднее смещение отслеживаемых точек по горизонтали и вертикали в пересчёте на ширину 402 пункта. Направление вниз положительное.
- `speed` берёт большее из модуля среднего перемещения и 75 % от третьего квартиля длин векторов. При недостатке точек записан ноль.
- `return` ищет краткие всплески контраста с возвратом, `hold` отмечает возможную остановку в потоке движения. Выход панели, блик, касание и анимированный стикер тоже могут дать высокий балл. Для этих сигналов нужен просмотр фрагмента.
- `error_v4` и `error_v5` показывают абсолютное отклонение скорости от эталона в одном кадре.

В summary.tsv поле `motion_distance` показывает среднее абсолютное расхождение со скоростью эталона после сглаживания по пяти кадрам. У 48 из 64 пар это значение уменьшилось. В отчёте среднее по роликам рассчитано с одинаковым весом для каждой сцены. Это ориентир для поиска расхождений в движении. Он зависит от шрифта, формы элементов и числа мелких движущихся объектов. Художественное качество и совпадение отступов оцениваются отдельно.

Для анализа каждый кадр приведён к яркостному изображению 288 × 432. Слои и мелкие детали дополнительно проверялись на увеличенных фрагментах. Проверка декодирования, временных меток и контрольных сумм первого и последнего кадра использует исходное разрешение.

Индексы во внутренних JSON и Python начинаются с нуля. В соседней папке audit файл frame-pass.json содержит SHA-256 всех 192 исходных и итоговых файлов с путями к измерениям на этом Mac.
""")
a=P/'pipeline/review5-android'
for name in ('article6.py','scroll6.py','bakery6.py'):
 shutil.copy2(V/name,a/'post'/name)
p=a/'post/hooks.json'
h=json.load(open(p));h['Android/rich_formatting']=['scroll6']
p.write_text(json.dumps(h,indent=2))
p=a/'audit/report.json'
h=json.load(open(p))
h['rich_formatting'].update(postModule='scroll6',review='Новая съёмка редактора. Для длинной прокрутки совмещены перекрывающиеся фрагменты страницы из дубля. Фото раскрывается из скрепки, таблица через линзу. Возврат использует article6.')
h['business_location']['review']='Скорректированы отступы адреса, положение карты и траектория маркера. Исправлены двойная строка состояния и просвет фона на последнем кадре раскрытия.'
p.write_text(json.dumps(h,ensure_ascii=False,indent=2))
p=a/'README.md';s=p.read_text()
if 'scroll6.py' not in s:
 s+="""
## Финальный монтаж

В финальном Rich Formatting прокрутка выполняется в `post/scroll6.py`. Она использует снятые фрагменты редактора, зарегистрированные по общим строкам. Возврат в чат использует функцию из `article6.py`. В `bakery6.py` учтена последняя коррекция маски карты.

Общий комплект для двух платформ сохранён в `../review5-ios/post`, включая настройки Message Privacy и 4 GB Uploads. В `../review5-ios/audit/frames` лежат все покадровые сравнения. Контрольные суммы и проверка финальных MP4 Android находятся в `audit/exports`.
"""
 p.write_text(s)
for name in ('auditnotes.py','proofs.zsh','audit.py','checkbg.py','kit.py','aligndoc.py','rsrc.py'):
 shutil.copyfile(V/name,f.parent.parent/'post'/name)
for name in ('Ревью.txt','Проверка.txt'):shutil.copy2(O/name,f.parent/name)
print('TSV',len(rows),total,'android exports',len(list((a/'audit/exports').glob('*.json'))))

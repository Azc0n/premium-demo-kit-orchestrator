"""Build an offline before/after viewer from two complete, signed playlists."""
import argparse
import hashlib
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import cv2 as cv
import numpy as np

from names import names
from scene_spec import SCENE
from text_checks import read_frames
from wall_clock import at, OUTPUT_FRAMES

# Exact 60 Hz frames, zero-based. Only the vertical crop varies.
POINTS = [
    ('iOS', 'no_ads', 40, 781, 'Пост под кнопками канала'),
    ('Android', 'no_ads', 38, 781, 'Пост под кнопками канала'),
    ('iOS', 'no_ads', 235, 768, 'Возвращение опроса'),
    ('Android', 'no_ads', 237, 768, 'Возвращение опроса'),
    ('iOS', 'more_upload', 275, 807, 'Вкладки при закрытии панели'),
    ('iOS', 'animated_emoji', 260, 766, 'Эмодзи под переключателем'),
    ('iOS', 'more_upload', 362, 799, 'Чат под полем ввода'),
    ('iOS', 'more_upload', 284, 682, 'Текст при отправке файла'),
    ('iOS', 'more_upload', 288, 852, 'Закрытие выбора файла'),
    ('Android', 'more_upload', 370, 748, 'Проход сообщения за полем'),
    ('Android', 'translations', 89, 0, 'Текст за панелью перевода'),
    ('Android', 'faster_download', 278, 0, 'Верх списка загрузок'),
    ('iOS', 'voice_to_text', 624, 766, 'Фото под полем ввода'),
    ('Android', 'voice_to_text', 156, 0, 'Сообщения под шапкой'),
    ('iOS', 'quick_replies', 573, 730, 'Прокрутка за полем ввода'),
    ('Android', 'quick_replies', 533, 0, 'Верх чата при прокрутке'),
    ('iOS', 'business_bots', 138, 735, 'Снимок под полем ввода'),
    ('iOS', 'business_bots', 143, 0, 'Сообщение за панелью бота'),
    ('Android', 'business_bots', 211, 0, 'Шапка чата'),
    ('Android', 'business_bots', 184, 747, 'Подпись при появлении фото'),
    ('iOS', 'infinite_reactions', 450, 771, 'Реакции за полем ввода'),
    ('Android', 'infinite_reactions', 511, 0, 'Верх чата при прокрутке'),
    ('Android', 'last_seen', 687, 640, 'Возврат из настроек'),
    ('Android', 'greeting_message', 245, 661, 'Выход сообщения'),
    ('Android', 'away_message', 245, 661, 'Выход сообщения'),
    ('iOS', 'greeting_message', 125, 741, 'Появление сообщения'),
    ('iOS', 'away_message', 125, 741, 'Появление сообщения'),
    ('iOS', 'todo', 365, 741, 'Появление списка'),
    ('Android', 'todo', 455, 0, 'Строка состояния'),
    ('Android', 'wallpapers', 668, 0, 'Верх чата после смены обоев'),
    ('Android', 'rich_formatting', 32, 0, 'Строка состояния'),
    ('Android', 'effects', 935, 0, 'Строка состояния'),
    ('Android', 'ai_compose', 135, 0, 'Строка состояния'),
    ('Android', 'ai_compose', 1070, 716, 'Возврат к началу ролика'),
    ('iOS', 'no_ads', 96, 702, 'Хвостик рекламной карточки при нажатии'),
    ('Android', 'no_ads', 96, 702, 'Нижние скругления при нажатии'),
    ('iOS', 'no_ads', 80, 675, 'Стикер за кнопками канала'),
    ('Android', 'no_ads', 65, 675, 'Стикер за кнопками канала'),
    ('iOS', 'no_ads', 247, 358, 'Стикер и начало опроса'),
    ('Android', 'no_ads', 261, 0, 'Выход стикера за край экрана'),
    ('iOS', 'todo', 488, 640, 'Пять отметок рядом с текстом'),
    ('iOS', 'infinite_reactions', 272, 299, 'Движение строк с реакциями'),
    ('iOS', 'infinite_reactions', 283, 320, 'Замедление прокрутки реакций'),
    ('Android', 'effects', 393, 218, 'Прокрутка при выборе эффекта'),
    ('Android', 'infinite_reactions', 665, 165, 'Повторное открытие реакций'),
    ('Android', 'infinite_reactions', 669, 243, 'Нижний ряд реакций'),
    ('iOS', 'infinite_reactions', 197, 286, 'Положение пикера при прокрутке'),
    ('iOS', 'voice_to_text', 552, 616, 'Текст над реакцией'),
    ('Android', 'voice_to_text', 569, 636, 'Нажатие на реакцию'),
    ('Android', 'business_bots', 176, 0, 'Имя и кнопка активного бота'),
    ('Android', 'business_bots', 375, 0, 'Имя и кнопка остановленного бота'),
    ('Android', 'infinite_reactions', 151, 0, 'Жесты при первом открытии'),
]


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def build(before, review, out, workers):
    cv.setNumThreads(1)
    old, new = [(root / 'clips.json').read_bytes() for root in (before, review)]
    first, second = [json.loads(x)['clips'] for x in (old, new)]
    out.mkdir(exist_ok=True, parents=True)
    dest = out / 'frames'
    dest.mkdir(exist_ok=True)
    def frame_for(point, entry):
        platform, scene, tick, *_ = point
        if scene == 'wallpapers' and entry['frames'] == OUTPUT_FRAMES:
            return at(platform, tick)
        return tick

    # The player links to the delivered exposure. The old comparison
    # follows the same event even when the cut has grown in length.
    points = []
    for point in POINTS:
        platform, scene, _, y, caption = point
        tick = frame_for(point, second[f'en/{platform}/{scene}'])
        points.append([platform, scene, tick, y, caption, SCENE[scene]['title']])
    data = {'languages': names, 'edition': json.loads(new)['edition'],
            'previous': digest(old), 'current': digest(new),
            'points': points,
            'films': {}}
    groups = {}
    for i, (platform, scene, _, y, _) in enumerate(POINTS):
        for code in names:
            key = f'{code}/{platform}/{scene}'
            groups.setdefault(key, []).append((i, y))

    def generate(key):
        code = key.split('/')[0]
        record = {'file': second[key]['file'], 'before': first[key]['sha256'],
                  'after': second[key]['sha256']}
        for phase, base, entry in [('before', before, first[key]), ('after', review, second[key])]:
            path = base / entry['file']
            if digest(path.read_bytes()) != entry['sha256']:
                raise ValueError(f'Changed take {path}')
            for i, y in groups[key]:
                t = frame_for(POINTS[i], entry)
                frames = [frame[y:min(1170, y+530)].copy()
                          for _, frame in read_frames(path, t-1, t+2)]
                if not cv.imwrite(str(dest / f'{code}-{i}-{phase}.jpg'), np.vstack(frames),
                                  [cv.IMWRITE_JPEG_QUALITY, 96]):
                    raise OSError('Cannot save frame comparison')
        return key, record

    with ThreadPoolExecutor(workers) as pool:
        for n, (key, row) in enumerate(pool.map(generate, groups), 1):
            data['films'][key] = row
            if not n % 50:
                print(f'{n}/{len(groups)}', flush=True)
    manifest = json.dumps(data, ensure_ascii=False)
    (out / 'frames.json').write_text(manifest)
    template = Path(__file__).with_suffix('.html').read_text()
    (out / 'index.html').write_text(template.replace('__REPORT__', manifest.replace('</', '<\\/')))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--before', type=Path, required=True)
    cli.add_argument('--review', type=Path, required=True)
    cli.add_argument('--out', type=Path)
    cli.add_argument('--workers', type=int, default=2)
    args = cli.parse_args()
    build(args.before, args.review, args.out or args.review / 'edge-review', args.workers)


if __name__ == '__main__':
    main()

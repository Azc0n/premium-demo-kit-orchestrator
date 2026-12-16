# Telegram Premium для iOS · версия 5

В `clips` лежат сценарии, профили и журнал выбора кадров. Для Last Seen, Message Privacy и Message Privacy Legacy сохранены отдельные состояния экрана. Копии сессий предыдущего выпуска используют те же настройки.

Сначала запустите `.venv/bin/python tools/prepare.py` в корне репозитория. Перейдите в `.local/project/pipeline/review5-ios` и проверьте все 35 сценариев. Настройка симулятора и сборка описаны в [инструкции клиента](../../clients/ios/DEMO.md).

```sh
python3 replay.py all --check
```

Пример новой съёмки на симуляторе проекта с собранным Telegram в режиме демо.

```sh
python3 replay.py quick_replies
```

Команда сохраняет новую исходную запись. Для точного повтора нужны прежняя версия приложения, содержимое медиатеки, ресурсы демо и настройки симулятора. Пути в профилях раскрываются при подготовке рабочей копии. В `takes.json` записаны пути к исходным захватам, промежуточным файлам и хеш каждого финального видео. Поле `newSession` отмечает новые записи. Имена ресурcов в `identified` означают точное совпадение файла с коллекцией.

Папка `post` хранит монтажные скрипты в помощь разработчику. Для экспорта из сохранённых дублей используйте [инструкцию по монтажу](../../studio/README.md). Путь `@STUDIO@` в служебных данных описывает исходную сессию. В `audit/selected.json` перечислены все 64 результата, в `audit/moments.json` указаны фрагменты плеера. Индексы в скриптах начинаются с нуля.

Новые съёмки iOS в пятом выпуске

`advanced_chat_management`, `animated_userpics`, `away_message`, `business_bots`, `business_intro`, `effects`, `emoji_status`, `faster_download`, `greeting_message`, `infinite_reactions`, `no_ads`, `peer_colors`, `pm_noforwards`, `rich_formatting`, `saved_tags`, `todo`, `translations`, `voice_to_text`, `wallpapers`.

## Медиатека Wallpapers

Для чистого тестового симулятора перед первым запуском `wallpapers` импортируйте 12 снимков по очереди от 12 к 01. Выполните команду из каталога `.local/project/pipeline/review5-ios`, указав в `DEMO_UDID` идентификатор загруженного симулятора. Повторный импорт создаст дубликаты.

```sh
for n in 12 11 10 09 08 07 06 05 04 03 02 01
do
  xcrun simctl addmedia "${DEMO_UDID:?}" ../clips/wallpapers/assets/gallery/"$n"-*.jpg || break
  sleep 1
done
```

В галерее `05-eiffel.jpg` должен оказаться пятым по новизне, во втором ряду и втором столбце. Скрипт записи выдаёт разрешение на чтение медиатеки. Другие снимки на устройстве могут повлиять на порядок миниатюр.

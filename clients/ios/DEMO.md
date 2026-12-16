# Telegram Premium для iOS

Сборка для iOS Simulator использует Telegram 13.5.1. Исходники взяты из ветки `master` проекта `peter-iakovlev/telegram-ios` на GitLab, коммит `bbe92758dcd4cdb962a366e80d9f6bea403cea05` от 14 декабря 2026 года. В этой версии Profile v2 открывается по умолчанию. Изменения демо перенесены с предыдущего снимка 13.2, для которого базой сравнения служил `8b1c60e7c4e06121170f0b74aa181022db736d75`.

## Состав

- Демо-режим запускается аргументом `--wallet-demo`. Код находится в `submodules/TelegramCore` и `submodules/TelegramUI`. Сценарии используют собственную локальную историю. Сообщения поступают в Postbox по порядку через `.InOrder`. После записи исходных сообщений демо закрывает диапазоны истории и тегов, в том числе промежуток до первого тестового идентификатора. Её заполнение учтено в `submodules/Postbox/ClaimCallers.txt`.
- Новый экран профиля находится в `submodules/TelegramUI/Components/PeerInfo/ProfileScreen`. Демо получает координаты аватара, карты и кнопки часов работы непосредственно из его представлений. В предыдущей версии часть этих целей находилась в `PeerInfoScreen`. Общая подготовка данных теперь подключена в `PeerInfoData/Sources/PeerInfoData.swift`.
- При запуске с `--wallet-demo` в `SharedAccountContext.swift` список чатов создаётся через встроенный `ChatListControllerImpl`, а вкладка настроек через `PeerInfoScreenImpl`. По ним сценарии находят строки и считывают положение прокрутки перед записью. Сам чат использует штатный `ChatControllerImpl`. Профиль всегда открывается в `ProfileScreen` версии 2. При обычном запуске выбор экранов по-прежнему зависит от настроек клиента.
- В режиме `--wallet-demo` история под прозрачными панелями чата размывается на отдельном слое. В `WallpaperEdgeEffectNodeImpl.swift` верхняя граница использует радиус до 10 pt, нижняя до 7 pt. В `ChatControllerNode.swift` нижний эффект включён только для демо. Содержимое кнопок, строка ввода и заголовок остаются на переднем плане.
- В `OfflineDemoReportProfile.swift` сцена `ai_compose` без явного акцента использует индиго и кремовый фон исходящих сообщений. Сцены `animated_emoji` и `voice_to_text` с параметром `accentColor` равным `purple` используют фиолетовый акцент и светло-сиреневые сообщения. Штатная тема Telegram рассчитывает оттенок времени и галочек по цвету сообщения. Профили по-прежнему задают обои чата.
- В демо Sweet Bakery компонент `StringForMessageTimestampStatus.swift` отображает час и минуту в пузырях сообщений без AM и PM. Формат действует только в профилях `greeting_message` и `away_message`. Для вечерней сцены в `OfflineDemoReportProfile.swift` задаётся бирюзовый фон исходящего сообщения, в том числе для автоматической ночной темы.
- В `tools/promo-demo` хранятся вспомогательные скрипты, `appstore` и `qr-studio`. Анимации звёзд находятся в `submodules/TelegramUI/Resources/Animations/star_up` и `Telegram/Telegram-iOS/Resources`. Общее описание демо есть в [docs/promo-demos.md](docs/promo-demos.md).
- [SNAPSHOT.json](SNAPSHOT.json) содержит версии, ревизии зависимостей и перечень файлов демо. В `changedNative` указаны добавленные и удалённые строки интеграции с основной программой относительно указанного коммита GitLab.
- Записи версии 5 делались на версии 13.2. [Профили и сценарии](../../pipeline/review5-ios) сохранены. В новой версии внешний вид и геометрия экранов могут отличаться от уже снятых дублей.

## Сборка для симулятора

Нужны macOS, Apple Silicon и Python 3. В клиенте указана версия Xcode 27.1. При подготовке текущей сборки использовался Xcode 27.2 (27B52) с ключом `--overrideXcodeVersion`. Версии Bazel и других инструментов перечислены в [versions.json](versions.json). Отдельно инициализировать подмодули Git не нужно. Первый запуск Bazel может загрузить зависимости компилятора и собрать модули Lean.

Внешние настройки приложения и каталог тестовых профилей указываются через `IOS_CONFIG` и `IOS_SIGNING`. На машине, где готовился исходный проект, соответствующие файлы находятся в `telegram-ios-master/build-system/appstore-configuration.json` и `telegram-ios-master/build-system/fake-codesigning`. Для другой рабочей среды используйте [шаблон конфигурации](build-system/template_minimal_development_configuration.json) и [инструкцию клиента](README.md). Исполняйте команду в `clients/ios`. Путь к каталогу Bazel должен быть без пробелов.

```sh
python3 build-system/Make/Make.py \
  --overrideXcodeVersion \
  --bazelUserRoot "${BAZEL_USER_ROOT:-$HOME/telegram-bazel-root}" \
  --cacheDir "$HOME/telegram-bazel-cache" \
  build --configurationPath "${IOS_CONFIG:?}" \
  --codesigningInformationPath "${IOS_SIGNING:?}" \
  --buildNumber=1 --configuration=release_sim_arm64
```

Для записи нужны Python 3, ffmpeg и ffprobe. Установите `DEMO_UDID` для выбора симулятора. Если идентификатор сборки отличается от `ph.telegra.Telegraph`, укажите его в `DEMO_BUNDLE_ID`. Используйте отдельный чистый симулятор. Для подготовки профилей и запуска сценариев следуйте [инструкции по записи](../../pipeline/review5-ios/README.md).

## Отличия снимка от исходного репозитория

- Требуемая клиенту ревизия `tgcalls` `dcdf2fb86e03d3ebc935df769c23ba15b80b2cb1` отсутствовала в доступных репозиториях. Для симулятора использована локальная совместимая версия `9437d612ae67620d25ae5cbd96c91ed0f831ed5a`. В ней отсутствует метод установки предела разрешения отправляемого видео во время звонка. Вызов в `OngoingCallThreadLocalContext.mm` пропущен. Сценарии промо этот метод не используют.
- Конфигурация для публикации, сертификаты, ключи, учётные данные сервисов, история Git и локальные сборки исключены. Для нескольких сетевых сервисов оставлены пустые значения. Тег локального ключа заменён на отдельное имя. Фреймворк `RecaptchaEnterprise.xcframework` требуется при сборке. Исключена часть криптографических тестовых данных. TDLib собирается с `BUILD_TESTING=OFF`, поскольку тестовые каталоги этой библиотеки отсутствуют.
- 22 речевые модели `tinyasr` используются тестами на компьютере. Для сборки и записи приложения они не нужны. При желании их можно восстановить из фиксированной ревизии `dkaraush/tinyasr` с GitHub. Скрипт проверяет SHA-256 каждого файла по [манифесту](third-party/tinyasr/models.lock.json). Ключ `--repository` позволяет передать существующую локальную копию Git с нужной ревизией.

```sh
python3 third-party/tinyasr/restore-models.py
python3 third-party/tinyasr/restore-models.py --check
```

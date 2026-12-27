# Примеры maxo

Для первого запуска подойдёт [эхо-бот](echo_bot.py). Если токена пока нет,
[проверьте диалог без подключения к MAX](#без-токена).

Команды рассчитаны на Bash, Python 3.12-3.14 и [uv](https://docs.astral.sh/uv/).
Выполняйте их из корня репозитория. Установите зависимости проекта один раз.

```bash
uv sync --all-groups
```

## Эхо-бот

Получите токен тестового бота на [платформе MAX](https://business.max.ru/self).
Выполните команду, вставьте токен и нажмите Enter. Ввод не отображается.

```bash
read -rs TOKEN
```

```bash
export TOKEN
uv run python examples/echo_bot.py
```

Напишите боту в личном чате. Он повторит текст, а на сообщение без текста
ответит «Текста нет». Остановите его сочетанием Ctrl+C.

Для других примеров с long polling подставьте имя файла из таблицы
вместо `echo_bot.py`. Запускайте по одному процессу на токен. Для бота с активным
вебхуком используйте [примеры вебхуков](#вебхуки).

## Сообщения и обработчики

| Пример | Что попробовать |
| --- | --- |
| [keyboards.py](keyboards.py) | Отправьте `/start` и нажмите «Колбэк». Бот ответит на нажатие. Раскладку кнопок задаёт `KeyboardBuilder.adjust`. |
| [html_markdown.py](html_markdown.py) | Выделите часть текста жирным и отправьте сообщение. Сравните, как бот воспроизводит исходную разметку в HTML и Markdown. |
| [text_formatting.py](text_formatting.py) | По `/start` бот собирает текст с заголовком, списками, ссылкой и упоминанием отправителя. |
| [send_attachments.py](send_attachments.py) | Выберите `/image`, `/file`, `/audio` или `/video`. Бот загружает один файл из [files](files/) и повторно отправляет полученное вложение через `to_request()`. |
| [attachments_from_user.py](attachments_from_user.py) | Отправьте фото или стикер. Бот назовёт тип вложения и вернёт его в тот же чат. |
| [all_updates.py](all_updates.py) | Отправьте и отредактируйте сообщение. Для каждого типа события есть обработчик, но `bot_admin_permissions_changed` приходит только через вебхук. |
| [errors_handling.py](errors_handling.py) | Сравните `/age 20` и `/name Анна` с командами без аргументов. Для `InvalidAge` есть отдельный обработчик, остальные ошибки попадут в общий. |

В [multi_file_bot](multi_file_bot/main.py) приветствие и эхо вынесены в
[разные роутеры](multi_file_bot/handlers/). Отправьте `/start`, затем
любой текст. Если `TOKEN` не задан, бот прочитает `BOT_TOKEN`.

```bash
uv run python -m examples.multi_file_bot.main
```

## Фильтры, мидлвари и зависимости

| Пример | Что попробовать |
| --- | --- |
| [custom_filter.py](custom_filter.py) | Сравните `привет` и `Привет`. Фильтр пропустит только первое сообщение. |
| [context_from_filter.py](context_from_filter.py) | Отправьте `Привет`. Фильтр передаст имя отправителя через `ctx`, а хендлер поздоровается по имени. |
| [filters_and_middlewares.py](filters_and_middlewares.py) | Отправьте `gojo`, затем `gojo maki` или `sukuna`. Следите за выводом в терминале. Внешняя мидлварь срабатывает до фильтров, внутренняя только после успешной проверки. |
| [chat_action.py](chat_action.py) | Пока бот готовит ответ на `/report` или `/file`, он показывает в чате набор текста или отправку файла. В итоге приходит текст. |
| [flags.py](flags.py) | Вызовите `/limited` дважды за пять секунд. Второй вызов отклонит мидлварь. Сравните флаги действий в чате на хендлерах `/typing`, `/photo` и `/file`. |
| [dishka_integration.py](dishka_integration.py) | На `/start` ответит хендлер, который получает сервис приветствия через `FromDishka`. |
| [dishka_middleware.py](dishka_middleware.py) | Отправьте любой текст. Мидлварь получает сервис из контейнера текущего запроса и передаёт готовое приветствие в хендлер через `ctx`. |

В примере с `auto_inject=True` диспетчеру нужен контейнер и при остановке.
Поэтому в `dp.workflow_data[CONTAINER_NAME]` записан контейнер приложения.
Оба примера закрывают его в `finally`.

## Состояния и диалоги

Начните с `/start`. Повторная команда запускает анкету или диалог заново.
В этих примерах состояние хранится в памяти процесса. Для Redis см.
[общую FSM в Telegram и MAX](tg_max_one_fsm/README.md).

| Пример | Что попробовать |
| --- | --- |
| [fsm_basic.py](fsm_basic.py) | Введите имя, выберите «Да» и укажите язык программирования. «Нет» завершает опрос раньше, `отмена` прерывает его. |
| [fsm_router.py](fsm_router.py) | Введите имя и возраст. Если вместо возраста отправить слово, бот останется на том же шаге. |
| [dialogs_router.py](dialogs_router.py) | Любое сообщение открывает первое окно. Сравните переходы по `Next` и `Back` с переходом по имени состояния через `SwitchTo`. |
| [dialogs_form.py](dialogs_form.py) | Введите имя, выберите возрастную группу и нажмите «Готово». Ответы сохраняются в `dialog_data`. |
| [dialogs_list_group.py](dialogs_list_group.py) | Выберите товар. `ListGroup` создаёт кнопку для каждого элемента, а по его ID открывается карточка с ценой. |
| [dialogs_subdialog.py](dialogs_subdialog.py) | Откройте «Настройки». Кнопка «Назад» закрывает дочерний диалог через `Cancel` и возвращает в главное меню. |
| [dialogs_confirm_button.py](dialogs_confirm_button.py) | Выберите пиццу и подтвердите или отмените заказ. У `ConfirmButton` для этих действий разные обработчики. |
| [dialogs_two_step_media_edit.py](dialogs_two_step_media_edit.py) | Листайте фото, затем выберите «Окно с обходом». Если на iOS превью не совпадает с файлом, `two_step_media_edit=True` позволяет заменить медиа в два шага. При этом сообщение может мигнуть. |
| [dialogs_parallel_callback.py](dialogs_parallel_callback.py) | Нажмите «Пинг». Бот параллельно отвечает на колбэк и обновляет счётчик. |

Для диалогов в памяти создайте
`Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))`.
Параметр `with_destiny=True` нужен даже для одного стека. Подключите диалоги
через `dp.include(...)`, затем вызовите `setup_dialogs(dp)`.

Обычный `Dialog` сам отвечает на колбэк. Если окно нужно обновить, он сначала
вызывает `show()` и только потом подтверждает нажатие. Параллельный вариант
переопределяет внутренний метод `Dialog._callback_handler`, чтобы не ждать
обновления окна перед ответом на колбэк. При ошибке одной операции
`asyncio.TaskGroup` может отменить вторую и выбросить `ExceptionGroup`.

В [галерее виджетов](mega/bot.py) по `/start` открывается меню на английском.
Попробуйте `Scrolling widgets` для постраничного вывода и `Date and time` для
календаря. В разделе `Link Preview` бот отправляет новое сообщение, потому что
при редактировании нельзя изменить `disable_link_preview`.
Галерея использует `magic_filter` и Babel. Оба пакета входят в окружение
после `uv sync --all-groups`.

```bash
uv run python -m examples.mega.bot
```

## Без токена

[dialogs_testing.py](dialogs_testing.py) открывает меню, нажимает «Подробнее»
и проверяет новое окно и ответ на колбэк. `BotClient` и `MockMessageManager`
позволяют выполнить сценарий без сети и базы данных.

```bash
uv run python examples/dialogs_testing.py
```

[dialogs_preview.py](dialogs_preview.py) записывает в текущий каталог
`preview.html` и диаграмму `maxo_dialog.png`. Для PNG нужны зависимости
`maxo[preview]` (уже установлены) и системный Graphviz с командой `dot`.
На macOS установите его через `brew install graphviz`, на Debian или Ubuntu
через `apt-get install graphviz`.

```bash
uv run python examples/dialogs_preview.py
```

Для просмотра HTML без Graphviz запустите сервер и откройте
[превью](http://127.0.0.1:9876/). С Graphviz доступна и
[диаграмма переходов](http://127.0.0.1:9876/transitions).
Используйте сервер в доверенной сети. Он не ограничивает доступ с других
машин локальной сети.

```bash
uv run maxo-dialog-preview examples/dialogs_preview:router
```

## Запросы без диспетчера

Оба скрипта используют `TOKEN` и завершаются без запуска long polling.

- [bot_middlewares.py](bot_middlewares.py) выводит имя и ID бота через
  `bot.me()`. Мидлварь клиента пишет в лог метод и код ответа.
  При сетевой или серверной ошибке мидлварь бота повторяет только GET,
  максимум три раза.
  Переданный в `Bot` клиент закрывается при выходе из `async with`.
- [without_dp.py](without_dp.py) сразу отправляет одно сообщение.
  Перед запуском выполните `read -r CHAT_ID`, введите числовой ID тестового
  чата и нажмите Enter. Если не задать `MESSAGE`, бот отправит «Привет, мир!».

```bash
uv run python examples/bot_middlewares.py
CHAT_ID="$CHAT_ID" MESSAGE='Проверка' uv run python examples/without_dp.py
```

## Вебхуки

Выберите [aiohttp](webhook_aiohttp.py) или [FastAPI](webhook_fastapi.py).
Задайте `TOKEN` до импорта модуля. В выбранном файле замените адрес
`https://example.com/webhook` в `StaticRouting` на свой публичный HTTPS-адрес,
а значение в `StaticSecretToken` на собственный секрет. Настройте пересылку
POST-запросов с этого адреса на тот же путь локального приложения.
При запуске бот регистрирует подписку в MAX. Отправьте ему текст для
проверки эха.

aiohttp слушает `127.0.0.1:8080`.

```bash
uv run python examples/webhook_aiohttp.py
```

Для FastAPI добавьте ASGI-сервер. Приложение `app` запускает и останавливает
движок вебхуков через `lifespan`.

```bash
uv run --with uvicorn python -m uvicorn examples.webhook_fastapi:app \
  --host 127.0.0.1 --port 8000
```

## Отслеживание изменений MAX Bot API

[swagger_watcher.py](swagger_watcher.py) ищет спецификацию в JavaScript на
`dev.max.ru/docs-api`. Скрипт зависит от формата данных на сайте и может
не найти спецификацию. При первой успешной проверке он сохраняет снимок
в `max-bot-api-openapi.json`. При изменениях отправляет разницу в выбранные
чаты. Путь задаёт `STATE_FILE`, интервал в секундах - `CHECK_INTERVAL`
(по умолчанию 3600).

Задайте хотя бы одну пару переменных окружения. Для MAX нужны `MAX_CHAT_ID`
и `MAX_TOKEN`, для Telegram - `TG_CHAT_ID` и `TG_TOKEN`. Команда с aiogram
подходит и для отправки в оба мессенджера.

```bash
uv run --with 'aiogram==3.34.0' python examples/swagger_watcher.py
```

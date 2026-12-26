# Общая FSM для Telegram и MAX

Запустите двух ботов, выберите состояние в Telegram и проверьте его
командой `/state` в MAX. [Бот для Telegram](tg/__main__.py) использует
aiogram, [бот для MAX](max/__main__.py) - maxo.

Работайте с тестовыми ботами в личных чатах. **Не передавайте
никому команду `/link` и свой `shared_id`.** В этом примере достаточно знать
ID, чтобы связать аккаунты. Для рабочего сервиса нужна отдельная проверка
владения обоими аккаунтами.

## Запуск

Выполняйте команды в Bash из корня репозитория. Подготовьте Python 3.12-3.14
и uv, как в [руководстве по примерам](../README.md). Пакеты aiogram и
aiosqlite добавятся на время запуска через `uv run --with`.

Оба процесса должны видеть одну и ту же базу Redis. Если Redis не запущен,
поднимите отдельный экземпляр через [Docker Compose](docker-compose.yml).
Пример публикует порт только на `127.0.0.1`.

```bash
docker compose -f examples/tg_max_one_fsm/docker-compose.yml run \
  --rm -d --name maxo-fsm-demo -p 127.0.0.1:6379:6379 redis
docker exec maxo-fsm-demo redis-cli ping
```

Дождитесь `PONG`. Если используете свой Redis, подставьте его адрес в
`REDIS_URL` в обоих терминалах.

### Первый терминал, Telegram

Выполните `read -rs TG_TOKEN`, вставьте токен Telegram-бота и нажмите
Enter. Ввод не отображается. Затем запустите бота.

```bash
export TG_TOKEN
export REDIS_URL='redis://127.0.0.1:6379/0'
uv run --with 'aiogram==3.34.0' --with aiosqlite python -m examples.tg_max_one_fsm.tg
```

### Второй терминал, MAX

Выполните `read -rs MAX_TOKEN`, введите токен бота MAX и нажмите Enter.

```bash
export MAX_TOKEN
export REDIS_URL='redis://127.0.0.1:6379/0'
uv run --with 'aiogram==3.34.0' --with aiosqlite python -m examples.tg_max_one_fsm.max
```

## Проверка

1. Отправьте `/start` каждому боту в личном чате. Боты пришлют команду
   `/link <shared_id>` и клавиатуру.
2. Отправьте боту в MAX команду `/link` с ID из Telegram. Одного раза достаточно.
   Дождитесь ответа «Аккаунты успешно связаны!».
3. В Telegram нажмите «Перейти в состояние 1». Отправьте `/state` в MAX
   и проверьте, что бот показывает `MyStates:state1`.
4. В MAX перейдите в состояние 2. Проверьте через `/state` в Telegram,
   что оно сменилось на `MyStates:state2`.
5. Нажмите «Очистить состояние» в любом чате. Теперь на `/state` второй
   бот ответит «Ваше текущее состояние: не задано».

## Как боты находят общее состояние

При первом обращении [UserRepo](user_repo.py) создаёт в таблице `users`
запись с отдельным `shared_id` для каждой пары «мессенджер и ID пользователя».
Оба процесса используют файл `examples/tg_max_one_fsm/db.sqlite`.
Он содержит идентификаторы пользователей. Не добавляйте его в Git.

Если с вашим аккаунтом уже связаны другие, команда `/link` меняет
`shared_id` сразу у всей группы. Если вы скопировали команду из Telegram в MAX,
со следующего запроса обе стороны используют состояние Telegram. Данные в
Redis со старого ключа не переносятся. Если целевого ID нет в `users`,
записи не меняются.

Оба диспетчера отключают встроенную FSM и подключают
`SharedFSMContextMiddleware` для [Telegram](tg/fsm_context.py) и
[MAX](max/fsm_context.py). Мидлвари подставляют `shared_id` в `chat_id`
и `user_id` контекста `FSMContext`. Ключ состояния в Redis совпадает
у обоих ботов и имеет вид `fsm:{shared_id}:{shared_id}:state`.

## Остановка

Нажмите Ctrl+C в обоих терминалах. Если запускали контейнер по инструкции,
остановите его командой `docker stop maxo-fsm-demo`. Docker удалит контейнер
благодаря `--rm`. Связи аккаунтов останутся в файле SQLite.

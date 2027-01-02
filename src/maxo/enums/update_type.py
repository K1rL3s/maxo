from enum import StrEnum


class UpdateType(StrEnum):
    """
    Объект `Update` описывает возможные события в чате или канале. Может возвращаться в следующих случаях:
        - Вы подписались на обновления через Webhook - при наступлении события MAX пришлёт [POST-запрос `/subscriptions`](https://dev.max.ru/docs-api/methods/POST/subscriptions), который содержит объект `Update`
        - Вы отправили [GET-запрос /updates](https://dev.max.ru/docs-api/methods/GET/updates) для получения обновлений через  Long Polling - в ответ вернётся объект `Update`

    >! Получение обновлений с помощью [Long Polling](https://dev.max.ru/docs-api/methods/GET/updates) ограничено по скорости и сроку хранения событий - этот способ не подходит для production-окружения. Рекомендуем на всех этапах работы использовать [Webhook](https://dev.max.ru/docs-api/methods/POST/subscriptions)

    ## Типы событий

    Чтобы добавить новые события в подписку или изменить старые, используйте [`POST /subscriptions`](https://dev.max.ru/docs-api/methods/POST/subscriptions)
        - `bot_added` - бот добавлен в чат или канал
        - `bot_started` - пользователь впервые начал общение с ботом или возобновил после остановки - нажал соответствующую кнопку в настройках бота в MAX
        - `bot_stopped` - пользователь остановил или удалил бота через настройки бота в MAX. Во втором случае одновременно с `bot_stopped` возвращается событие `dialog_removed`
        - `bot_removed` - бот удалён из чата или канала
        - `chat_title_changed` - пользователь изменил название чата или канала
        - `dialog_cleared` - пользователь очистил историю диалога с ботом
        - `dialog_muted` - пользователь отключил уведомления в диалоге с ботом
        - `dialog_unmuted` - пользователь включил уведомления в диалоге с ботом
        - `dialog_removed` - пользователь удалил диалог с ботом. Вместе с этим событием одновременно возвращается `bot_stopped` - при удалении диалога бот останавливается автоматически
        - `message_callback` - пользователь нажал на кнопку в чате или канале
        - `message_created` - отправлено сообщение или опубликован пост, в том числе по расписанию
        - `message_edited` - пользователь отредактировал сообщение в чате, пост в канале
        - `message_removed` - пользователь удалил сообщение из чата или канала
        - `comment_created` - пользователь или бот опубликовал новый комментарий. Для бота на свои действия события не приходят
        - `comment_edited` - пользователь или бот изменил комментарий в канале. Обратите внимание, боты могут изменять только свои комментарии. Для бота на свои действия события не приходят
        - `comment_removed` - пользователь или бот удалил комментарий. Для бота на свои действия события не приходят
        - `user_added` - в чат или канал добавлен или перешёл по ссылке новый пользователь
        - `user_removed` - пользователь удалён или покинул чат или канал
        - `bot_admin_permissions_changed` - изменены права бота-администратора в канале или групповом чате. Событие возвращается пока только через Webhook - для Long Polling недоступно
        - `scheduled_message_created` - создано отложенное сообщение или пост
        - `scheduled_message_edited` - изменено отложенное сообщение или пост
        - `scheduled_message_removed` - удалено отложенное сообщение или пост
        - `scheduled_message_failed` - не удалось отправить отложенное сообщение или пост

    ## Свойства объекта Update
    """

    BOT_ADDED = "bot_added"
    BOT_ADMIN_PERMISSIONS_CHANGED = "bot_admin_permissions_changed"
    BOT_REMOVED = "bot_removed"
    BOT_STARTED = "bot_started"
    BOT_STOPPED = "bot_stopped"
    CHAT_TITLE_CHANGED = "chat_title_changed"
    COMMENT_CREATED = "comment_created"
    COMMENT_EDITED = "comment_edited"
    COMMENT_REMOVED = "comment_removed"
    DIALOG_CLEARED = "dialog_cleared"
    DIALOG_MUTED = "dialog_muted"
    DIALOG_REMOVED = "dialog_removed"
    DIALOG_UNMUTED = "dialog_unmuted"
    MESSAGE_CALLBACK = "message_callback"
    MESSAGE_CREATED = "message_created"
    MESSAGE_EDITED = "message_edited"
    MESSAGE_REMOVED = "message_removed"
    SCHEDULED_MESSAGE_CREATED = "scheduled_message_created"
    SCHEDULED_MESSAGE_EDITED = "scheduled_message_edited"
    SCHEDULED_MESSAGE_FAILED = "scheduled_message_failed"
    SCHEDULED_MESSAGE_REMOVED = "scheduled_message_removed"
    USER_ADDED = "user_added"
    USER_REMOVED = "user_removed"

import logging
import os

from maxo import Bot, Dispatcher, html, md
from maxo.enums import TextFormat
from maxo.routing.filters import Command, CommandObject
from maxo.types import MessageCreated

dp = Dispatcher()


@dp.message_created(Command("bold"))
async def bold_handler(update: MessageCreated, command: CommandObject) -> None:
    text = command.args
    if not text:
        await update.answer_text("После /bold напиши текст")
        return

    await update.reply_text(html.strong(html.quote(text)), format=TextFormat.HTML)
    await update.reply_text(md.strong(md.quote(text)), format=TextFormat.MARKDOWN)


@dp.message_created()
async def text_decoration_handler(update: MessageCreated) -> None:
    body = update.message.body
    if not body.text:
        await update.answer_text("Отправь текст с форматированием")
        return

    await update.reply_text(text=body.html_text, format=TextFormat.HTML)
    await update.reply_text(text=body.md_text, format=TextFormat.MARKDOWN)


def main() -> None:
    logging.basicConfig(level=logging.DEBUG)
    bot = Bot(os.environ["TOKEN"])
    dp.run_polling(bot)


if __name__ == "__main__":
    main()

import logging
import os
from pathlib import Path

from maxo import Bot, Dispatcher
from maxo.routing.filters import Command, CommandObject
from maxo.types import MessageCreated
from maxo.utils.upload_media import FSInputFile

FILES = Path(__file__).parent / "files"
ATTACHMENTS = {
    "image": FSInputFile.image(FILES / "watermelon.jpg"),
    "file": FSInputFile.file(FILES / "watermelon.txt"),
    "audio": FSInputFile.audio(FILES / "watermelon.mp3"),
    "video": FSInputFile.video(FILES / "watermelon.mp4"),
}
dp = Dispatcher()


@dp.message_created(Command(*ATTACHMENTS))
async def attachments_handler(message: MessageCreated, command: CommandObject) -> None:
    sent = await message.send_media(ATTACHMENTS[command.command])
    if sent.body.attachments:
        await message.send_message(
            attachments=[item.to_request() for item in sent.body.attachments],
        )


@dp.message_created()
async def help_handler(message: MessageCreated) -> None:
    await message.answer_text("Выбери вложение: /image, /file, /audio или /video")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=os.environ["TOKEN"])
    dp.run_polling(bot)


if __name__ == "__main__":
    main()

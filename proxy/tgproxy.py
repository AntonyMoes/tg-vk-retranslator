import asyncio
import os
import uuid

from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile

from .message import UniversalMessage
from .chatproxy import ChatProxy


class TGProxy(ChatProxy):
    def __init__(self, token: str, chat: int, temp_file_location: str):
        self._chat: int = chat
        self._temp_file_location = temp_file_location
        self._proxies: list[ChatProxy] = list()

        self._bot: Bot = Bot(token, parse_mode=ParseMode.HTML)
        self._dispatcher = Dispatcher()
        self._dispatcher.message()(self.message_handler)

    async def run(self, *proxies: 'ChatProxy'):
        self._proxies = list(proxies)
        await self._dispatcher.start_polling(self._bot)

    async def message_handler(self, message: types.Message) -> None:
        print(message.chat.id, message.from_user.full_name, message.text)
        if message.chat.id != self._chat:
            return

        filename: str | None = None
        if message.photo is not None:
            filename = os.path.join(self._temp_file_location, str(uuid.uuid4()))
            await self._bot.download(message.photo[-1].file_id, filename)

        text = message.text if message.text is not None else message.caption
        message = UniversalMessage(author=message.from_user.full_name, text=text, photo=filename)

        await asyncio.gather(*map(lambda proxy: proxy.send(message), self._proxies))

        if filename is not None:
            os.remove(filename)

    async def send(self, message: UniversalMessage):
        text = f'<b>{message.author}:</b>'
        if message.text is not None:
            text += f'\n{message.text}'

        if message.photo is not None:
            await self._bot.send_photo(self._chat, FSInputFile(message.photo), caption=text)
            return

        await self._bot.send_message(self._chat, text)


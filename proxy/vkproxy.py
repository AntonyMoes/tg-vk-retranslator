import asyncio
import json
import os
import uuid
from random import randint

import aiofiles
import aiohttp
from aiovk import TokenSession, API
from aiovk.longpoll import BotsLongPoll

from .message import UniversalMessage
from .chatproxy import ChatProxy


class VKProxy(ChatProxy):
    def __init__(self, token: str, chat: int, group_id: int, temp_file_location: str):
        self._chat: int = chat
        self._temp_file_location = temp_file_location
        self._proxies: list[ChatProxy] = list()

        self._name_cache: dict[int, str] = dict()

        session = TokenSession(access_token=token)
        session.API_VERSION = '5.101'
        self._api = API(session)
        self._longpoll = BotsLongPoll(self._api, group_id=group_id)

    async def run(self, *proxies: 'ChatProxy'):
        self._proxies = list(proxies)

        while True:
            updates = (await self._longpoll.wait())['updates']
            for update in updates:
                if update['type'] != 'message_new':
                    continue

                obj = update['object']
                if obj['peer_id'] != self._chat:
                    continue

                from_id = obj['from_id']

                attachments = obj['attachments']
                photos = list()
                if len(attachments) > 0:
                    urls = list()
                    for attachment in attachments:
                        if attachment['type'] != 'photo':
                            continue

                        sizes: list = attachment['photo']['sizes']
                        filtered_sizes = filter(lambda size: size['type'] not in ['o', 'p', 'q', 'r'], sizes)
                        sorted_sizes = sorted(filtered_sizes, key=lambda size: size['height'], reverse=True)
                        best_url = list(sorted_sizes)[0]['url']
                        urls.append(best_url)

                    if len(urls) > 0:
                        async with aiohttp.ClientSession() as session:
                            for url in urls:
                                filename = os.path.join(self._temp_file_location, str(uuid.uuid4()))
                                async with session.get(url) as resp:
                                    if resp.status == 200:
                                        f = await aiofiles.open(filename, mode='wb')
                                        await f.write(await resp.read())
                                        await f.close()
                                        photos.append(filename)

                if self._name_cache.get(from_id) is None:
                    data = (await self._api('users.get', user_ids=str(from_id)))[0]
                    self._name_cache[from_id] = f'{data["first_name"]} {data["last_name"]}'

                if len(photos) == 0:
                    photos.append(None)

                text = obj['text']
                messages = [UniversalMessage(author=self._name_cache[from_id], text=(text if i == 0 else None), photo=photo) for (i, photo) in enumerate(photos)]
                for message in messages:
                    await asyncio.gather(*map(lambda proxy: proxy.send(message), self._proxies))

                for photo in photos:
                    if photo is not None:
                        os.remove(photo)

    async def send(self, message: UniversalMessage):
        text = f'{message.author}:'
        if message.text is not None:
            text += f'\n{message.text}'

        attachment: str | None = None
        if message.photo is not None:
            res = await self._api('photos.getMessagesUploadServer')
            upload_url = res['upload_url']

            data = aiohttp.FormData()
            data.add_field('photo', open(message.photo, 'rb'), filename='a.png')
            async with aiohttp.ClientSession() as session:
                result = await session.post(upload_url, data=data)
                save_data = json.loads(await result.text())

            res = await self._api('photos.saveMessagesPhoto', **save_data)
            photo = res[0]
            attachment = f'photo{photo["owner_id"]}_{photo["id"]}'

        params = {
            'peer_id': self._chat,
            'message': text,
            'random_id': str(randint(0, 2147483647)),
            'attachment': attachment,
        }
        await self._api('messages.send', **params)

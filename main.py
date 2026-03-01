import asyncio
import json
import logging
import sys
from dataclasses import dataclass

from aiogram import Dispatcher, types
from dacite import from_dict, exceptions

from proxy import TGProxy, VKProxy

CONFIG_FILE = 'config.json'
ERROR_CODE = 1


@dataclass
class Config:
    tg_token: str
    tg_chat_id: int
    vk_token: str
    vk_chat_id: int
    vk_group_id: int
    temp_file_location: str


dp = Dispatcher()


@dp.message()
async def echo_handler(message: types.Message) -> None:
    try:
        # Send a copy of the received message
        await message.send_copy(chat_id=message.chat.id)
    except TypeError:
        # But not all the types is supported to be copied so need to handle it
        await message.answer('Nice try!')


async def main() -> None:

    try:
        with open(CONFIG_FILE) as config_file:
            config_dict = json.load(config_file)
    except OSError:
        print(f'Could not open config file "{CONFIG_FILE}"')
        exit(ERROR_CODE)
    except json.JSONDecodeError as e:
        print(f'Config file invalid: {e}')
        exit(ERROR_CODE)

    try:
        config = from_dict(Config, config_dict)
    except exceptions.DaciteError as e:
        print(e)
        exit(ERROR_CODE)
    except Exception as e:
        print(type(e))
        print(e)
        exit(ERROR_CODE)

    tg = TGProxy(config.tg_token, config.tg_chat_id, config.temp_file_location)
    vk = VKProxy(config.vk_token, config.vk_chat_id, config.vk_group_id, config.temp_file_location)
    await asyncio.gather(tg.run(vk), vk.run(tg))


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())

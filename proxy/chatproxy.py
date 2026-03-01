import asyncio
from abc import ABC, abstractmethod

from .message import UniversalMessage


class ChatProxy(ABC):
    @abstractmethod
    async def run(self, token: str, chat: int, *proxies: 'ChatProxy'):
        pass

    @abstractmethod
    async def send(self, message: UniversalMessage):
        pass

from dataclasses import dataclass


@dataclass
class UniversalMessage:
    author: str
    text: str | None
    photo: str | None

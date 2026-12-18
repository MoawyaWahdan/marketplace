from pydantic import BaseModel
from typing import Annotated
from pydantic import BaseModel, StringConstraints


class MessageCreate(BaseModel):
    content: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=2000,
        ),
    ]


class MessagePublic(BaseModel):
    id: int
    chat_id: int
    sender_id: int
    content: str

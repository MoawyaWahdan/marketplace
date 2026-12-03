from fastapi import (
    APIRouter,
    HTTPException,
    status,
    Query,
)

import logging


from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from typing import Annotated

from app.models.chat import ChatDB
from app.models.message import MessageDB
from app.models.listing import ListingDB
from app.api.deps import UserDep, SessionDep
from app.schemas.chat import ChatPublic
from app.schemas.message import MessagePublic, MessageCreate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chats", tags=["Chats"])


@router.get(
    "/{listing_id}",
    response_model=ChatPublic,
    summary="Get chat for a buyer for specific listing",
    description=(
        "Retrieve the chat associated with the authenticated buyer "
        "and the specified listing. Returns 404 if no chat exists."
    ),
)
def get_chat_by_listing(user: UserDep, session: SessionDep, listing_id: int):
    chat_db = session.execute(
        select(ChatDB).where(
            ChatDB.listing_id == listing_id, ChatDB.buyer_id == user.id
        )
    ).scalar_one_or_none()

    if chat_db is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found"
        )

    return chat_db


@router.get(
    "/",
    response_model=list[ChatPublic],
    summary="Get a list of chats that belong to the user",
    description=(
        "Retrieve a paginated list of conversations starting at index 'offset', "
        "with up to 'limit' conversations, where the authenticated user is "
        "either the buyer or the listing seller."
    ),
)
def get_user_chats(
    user: UserDep,
    session: SessionDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):
    user_chats = (
        session.execute(
            select(ChatDB)
            .join(ListingDB, ChatDB.listing_id == ListingDB.id)
            .where((ChatDB.buyer_id == user.id) | (ListingDB.seller_id == user.id))
            .order_by(ChatDB.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        .scalars()
        .all()
    )

    return user_chats


def get_chat_seller_id(session, chat_db):
    return session.execute(
        select(ListingDB.seller_id).where(ListingDB.id == chat_db.listing_id)
    ).scalar_one()


def verify_chat_user(session, user, chat_id: int):
    chat_db = session.get(ChatDB, chat_id)
    if not chat_db:
        raise HTTPException(404, "chat does not exist")

    seller_id = get_chat_seller_id(session, chat_db)

    if user.id not in (chat_db.buyer_id, seller_id):
        raise HTTPException(status_code=403, detail="Not authorized")
    return chat_db


@router.get(
    "/{chat_id}/messages",
    response_model=list[MessagePublic],
    summary="Return chat messages",
    description="Return a list of 'limit' messages belongs to chat 'chat_id' starting at index 'offset'",
)
def get_chat_messages(
    chat_id: int,
    user: UserDep,
    session: SessionDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):

    verify_chat_user(session, user, chat_id)

    messages = (
        session.execute(
            select(MessageDB)
            .where(MessageDB.chat_id == chat_id)
            .order_by(MessageDB.created_at.desc(), MessageDB.id.desc())
            .offset(offset)
            .limit(limit)
        )
        .scalars()
        .all()
    )

    return messages


@router.post(
    "/{chat_id}/messages",
    response_model=MessagePublic,
    summary="Create chat message",
    description="Create a new message in an existing conversation",
)
def create_chat_message(
    chat_id: int,
    user: UserDep,
    session: SessionDep,
    message: MessageCreate,
):
    verify_chat_user(session, user, chat_id)

    db_message = MessageDB(
        **message.model_dump(),
        chat_id=chat_id,
        sender_id=user.id,
    )

    session.add(db_message)
    session.commit()
    session.refresh(db_message)

    return db_message


@router.post(
    "/{listing_id}",
    response_model=ChatPublic,
    summary="Create or retrieve chat for a listing",
    description="Create a chat between the authenticated buyer and the listing seller, or return the existing chat",
)
def create_chat(
    listing_id: int,
    user: UserDep,
    session: SessionDep,
):
    listing_db = session.get(ListingDB, listing_id)

    if listing_db is None:
        raise HTTPException(404, "Listing does not exist")

    if listing_db.seller_id == user.id:
        raise HTTPException(
            status_code=400,
            detail="Listing seller cannot initiate a chat with themselves",
        )

    existing_chat = session.execute(
        select(ChatDB).where(
            ChatDB.listing_id == listing_id,
            ChatDB.buyer_id == user.id,
        )
    ).scalar_one_or_none()

    if existing_chat:
        return existing_chat

    db_chat = ChatDB(listing_id=listing_id, buyer_id=user.id)

    try:
        session.add(db_chat)
        session.commit()
    except IntegrityError:
        session.rollback()

        existing_chat = session.execute(
            select(ChatDB).where(
                ChatDB.listing_id == listing_id,
                ChatDB.buyer_id == user.id,
            )
        ).scalar_one_or_none()

        if existing_chat:
            return existing_chat

        raise

    session.refresh(db_chat)
    return db_chat

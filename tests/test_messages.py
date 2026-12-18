from app.models.user import UserDB
from app.models.chat import ChatDB
from app.models.message import MessageDB
from sqlalchemy import select
from fastapi import status
from tests.helpers import (
    send_message,
    get_messages,
    create_chat_setup,
    generate_random_string_with_spaces,
    create_user_and_login,
)


def test_buyer_send_message(client, session):
    _, _, buyer, chat = create_chat_setup(client)

    # Buyer send message
    buyer_message = generate_random_string_with_spaces()

    message_data = send_message(
        client, chat["id"], buyer["access_token"], buyer_message
    )
    assert message_data["content"] == buyer_message
    assert message_data["chat_id"] == chat["id"]
    assert message_data["sender_id"] == buyer["id"]

    # verify database record
    message_db = session.scalars(
        select(MessageDB).where(MessageDB.id == message_data["id"])
    ).one()

    assert message_db.content == buyer_message
    assert message_db.sender_id == buyer["id"]
    assert message_db.chat_id == chat["id"]


def test_seller_send_message(client, session):
    seller, _, _, chat = create_chat_setup(client)

    # Seller send message
    seller_message = generate_random_string_with_spaces()
    message_data = message_data = send_message(
        client, chat["id"], seller["access_token"], seller_message
    )
    assert message_data["content"] == seller_message
    assert message_data["chat_id"] == chat["id"]
    assert message_data["sender_id"] == seller["id"]

    message_db = session.scalars(
        select(MessageDB).where(MessageDB.id == message_data["id"])
    ).one()

    assert message_db.content == seller_message
    assert message_db.sender_id == seller["id"]
    assert message_db.chat_id == chat["id"]


def test_get_messages(client):

    seller, _, buyer, chat = create_chat_setup(client)

    # Buyer sends message
    buyer_message = send_message(client, chat["id"], buyer["access_token"])

    # Seller sends message
    seller_message = send_message(client, chat["id"], seller["access_token"])

    messages_content = {buyer_message["content"], seller_message["content"]}
    messages_ids = {buyer_message["id"], seller_message["id"]}
    users_ids = {buyer["id"], seller["id"]}

    def verify_messages(user):

        messages_data = get_messages(client, chat["id"], user["access_token"])

        assert len(messages_data) == 2
        assert {m["content"] for m in messages_data} == messages_content
        assert {m["id"] for m in messages_data} == messages_ids
        assert {m["sender_id"] for m in messages_data} == users_ids

    verify_messages(seller)
    verify_messages(buyer)


def test_unauthorized_user_send_message(client):
    _, _, _, chat = create_chat_setup(client)

    unauthorized_chat_user = create_user_and_login(client)

    send_message(
        client,
        chat["id"],
        user_token=unauthorized_chat_user["access_token"],
        expected_status_code=status.HTTP_403_FORBIDDEN,
    )


def test_unauthorized_user_get_messages(client):
    _, _, _, chat = create_chat_setup(client)

    unauthorized_chat_user = create_user_and_login(client)
    get_messages(
        client,
        chat["id"],
        unauthorized_chat_user["access_token"],
        status.HTTP_403_FORBIDDEN,
    )


def test_unauthenticated_user_send_message(client):
    _, _, _, chat = create_chat_setup(client)

    # no token
    send_message(
        client,
        chat["id"],
        expected_status_code=status.HTTP_401_UNAUTHORIZED,
    )

    # invalid token
    send_message(
        client,
        chat["id"],
        user_token="invalid_token",
        expected_status_code=status.HTTP_401_UNAUTHORIZED,
    )


def test_unauthenticated_user_get_messages(client):
    _, _, _, chat = create_chat_setup(client)

    # no token
    get_messages(
        client,
        chat["id"],
        expected_status_code=status.HTTP_401_UNAUTHORIZED,
    )

    # invalid token
    get_messages(
        client,
        chat["id"],
        "invalid_token",
        status.HTTP_401_UNAUTHORIZED,
    )


def test_send_message_to_nonexist_chat(client):
    seller, _, buyer, chat = create_chat_setup(client)

    nonexist_chat_id = chat["id"] + 1

    # Seller send message
    send_message(
        client,
        nonexist_chat_id,
        user_token=seller["access_token"],
        expected_status_code=status.HTTP_404_NOT_FOUND,
    )

    # Buyer send message
    send_message(
        client,
        nonexist_chat_id,
        user_token=buyer["access_token"],
        expected_status_code=status.HTTP_404_NOT_FOUND,
    )


def test_get_messages_from_nonexist_chat(client):
    seller, _, buyer, chat = create_chat_setup(client)

    nonexist_chat_id = chat["id"] + 1

    # Seller tries to retrieve messages
    get_messages(
        client,
        nonexist_chat_id,
        seller["access_token"],
        status.HTTP_404_NOT_FOUND,
    )

    # Buyer tries to retrieve messages
    get_messages(
        client,
        nonexist_chat_id,
        buyer["access_token"],
        status.HTTP_404_NOT_FOUND,
    )


def test_send_empty_message(client):
    _, _, buyer, chat = create_chat_setup(client)

    send_message(
        client,
        chat["id"],
        buyer["access_token"],
        message="",
        expected_status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


def test_send_message_with_only_spaces(client):
    _, _, buyer, chat = create_chat_setup(client)

    send_message(
        client,
        chat["id"],
        buyer["access_token"],
        message="   ",
        expected_status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )

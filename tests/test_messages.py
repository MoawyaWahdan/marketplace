from app.models.user import UserDB
from app.models.chat import ChatDB
from app.models.message import MessageDB
from sqlalchemy import select
from fastapi import status
from tests.helpers import (
    send_message,
    create_chat,
    generate_random_string_with_spaces,
    create_user,
    create_user_and_login,
)


def test_buyer_send_message(client, session):
    _, _, buyer, chat = create_chat(client)

    # Buyer send message
    buyer_message = generate_random_string_with_spaces()
    response = client.post(
        f"/chats/{chat['id']}/messages",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
        json={"content": buyer_message},
    )

    assert response.status_code == 200, response.text

    message_data = response.json()
    assert message_data["content"] == buyer_message
    assert message_data["chat_id"] == chat["id"]
    assert message_data["sender_id"] == buyer["id"]

    message_db = session.scalars(
        select(MessageDB).where(MessageDB.id == message_data["id"])
    ).one()

    assert message_db.content == buyer_message
    assert message_db.sender_id == buyer["id"]
    assert message_db.chat_id == chat["id"]


def test_seller_send_message(client, session):
    seller, _, _, chat = create_chat(client)

    # Seller send message
    seller_message = generate_random_string_with_spaces()
    response = client.post(
        f"/chats/{chat['id']}/messages",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
        json={"content": seller_message},
    )

    assert response.status_code == 200, response.text

    message_data = response.json()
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

    seller, _, buyer, chat = create_chat(client)

    # Buyer sends message
    buyer_message = send_message(client, buyer, chat["id"])

    # Seller sends message
    seller_message = send_message(client, seller, chat["id"])

    messages_content = {buyer_message["content"], seller_message["content"]}
    messages_ids = {buyer_message["id"], seller_message["id"]}

    def verify_messages(user):
        response = client.get(
            f"/chats/{chat['id']}/messages",
            headers={"Authorization": f"Bearer {user['access_token']}"},
        )

        assert response.status_code == 200, response.text

        messages_data = response.json()

        assert len(messages_data) == 2
        assert {m["content"] for m in messages_data} == messages_content
        assert {m["id"] for m in messages_data} == messages_ids
        assert {m["sender_id"] for m in messages_data} == {
            buyer["id"],
            seller["id"],
        }

    verify_messages(seller)
    verify_messages(buyer)


def test_unauthorized_user_send_message(client):
    _, _, _, chat = create_chat(client)

    unauthorized_chat_user = create_user_and_login(client)

    send_message(
        client,
        unauthorized_chat_user,
        chat["id"],
        expected_status_code=status.HTTP_403_FORBIDDEN,
    )


def test_unauthorized_user_get_message(client):
    seller, _, buyer, chat = create_chat(client)

    unauthorized_chat_user = create_user_and_login(client)

    response = client.get(
        f"/chats/{chat['id']}/messages",
        headers={"Authorization": f"Bearer {unauthorized_chat_user['access_token']}"},
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN, response.text


def test_unauthenticated_user_send_message(client):
    _, _, _, chat = create_chat(client)

    # no token
    response = client.post(
        f"/chats/{chat['id']}/messages",
        json={"content": "Hello, is this available?"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED, response.text

    # invalid token
    response = client.post(
        f"/chats/{chat['id']}/messages",
        headers={"Authorization": "Bearer invalid_token"},
        json={"content": "Hello, is this available?"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED, response.text


def test_unauthenticated_user_get_message(client):
    seller, _, buyer, chat = create_chat(client)

    # no token
    response = client.get(
        f"/chats/{chat['id']}/messages",
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED, response.text

    # invalid token
    response = client.get(
        f"/chats/{chat['id']}/messages",
        headers={"Authorization": "Bearer invalid_token"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED, response.text


def test_send_message_to_nonexist_chat(client, session):
    seller, _, buyer, chat = create_chat(client)

    message = generate_random_string_with_spaces()
    nonexist_chat_id = chat["id"] + 1

    # Seller send message
    response = client.post(
        f"/chats/{nonexist_chat_id}/messages",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
        json={"content": message},
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND, response.text

    # Buyer send message
    response = client.post(
        f"/chats/{nonexist_chat_id}/messages",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
        json={"content": message},
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND, response.text


def test_get_messages_from_nonexist_chat(client):
    seller, _, buyer, chat = create_chat(client)

    nonexist_chat_id = chat["id"] + 1

    # Seller tries to retrieve messages
    response = client.get(
        f"/chats/{nonexist_chat_id}/messages",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND, response.text

    # Buyer tries to retrieve messages
    response = client.get(
        f"/chats/{nonexist_chat_id}/messages",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND, response.text

from app.models.user import UserDB
from app.models.chat import ChatDB
from sqlalchemy import select
from fastapi import status
from tests.helpers import create_user_and_login, create_listing, create_chat


def test_create_chat(client, session):
    # Create seller
    seller_data = {"username": "alice", "password": "abc", "email": "alice@gmail.com"}
    seller_response_data = create_user_and_login(client, seller_data)

    # Create listing
    listing_response_data = create_listing(client, seller_response_data["access_token"])

    # Create buyer
    buyer_data = {"username": "bob", "password": "abc", "email": "bob@gmail.com"}
    buyer_response_data = create_user_and_login(client, buyer_data)

    # Buyer creates chat
    response = client.post(
        f"/chats/{listing_response_data['id']}",
        headers={"Authorization": f"Bearer {buyer_response_data['access_token']}"},
    )

    assert response.status_code == 200, response.text

    chat_data = response.json()

    # Verify API response
    assert chat_data["listing_id"] == listing_response_data["id"]
    assert chat_data["buyer_id"] == buyer_response_data["id"]
    assert chat_data["messages"] == []

    # Verify database record
    chat = session.scalars(select(ChatDB).where(ChatDB.id == chat_data["id"])).one()

    assert chat.listing_id == listing_response_data["id"]
    assert chat.buyer_id == buyer_response_data["id"]


def test_create_chat_duplicate(client, session):

    seller, listing, buyer, chat_1 = create_chat(client)

    response = client.post(
        f"/chats/{listing['id']}",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
    )

    assert response.status_code == 200, response.text

    chat_2 = response.json()

    # Verify same chat is returned
    assert chat_1["id"] == chat_2["id"]

    # Verify only one chat exists in database
    chats = session.scalars(
        select(ChatDB).where(
            ChatDB.buyer_id == buyer["id"],
            ChatDB.listing_id == listing["id"],
        )
    ).all()

    assert len(chats) == 1
    assert chats[0].id == chat_1["id"]

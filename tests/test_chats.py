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

    _, listing, buyer, chat_1 = create_chat(client)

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


def test_get_buyer_chats(client):
    _, _, buyer, chat_1 = create_chat(client)
    _, _, _, chat_2 = create_chat(client, buyer=buyer)
    _, _, _, chat_3 = create_chat(client, buyer=buyer)

    # Get buyer chats
    response = client.get(
        "/chats",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
    )

    assert response.status_code == 200, response.text

    chats_data = response.json()

    assert len(chats_data) == 3

    for cd in chats_data:
        assert cd["buyer_id"] == buyer["id"]

    chat_ids = {cd["id"] for cd in chats_data}

    assert chat_ids == {
        chat_1["id"],
        chat_2["id"],
        chat_3["id"],
    }


def test_get_seller_chats(client):
    seller, listing_1, _, chat_1 = create_chat(client)
    _, listing_2, _, chat_2 = create_chat(client, seller=seller)
    _, listing_3, _, chat_3 = create_chat(client, seller=seller)

    # Get seller chats
    response = client.get(
        "/chats",
        headers={"Authorization": f"Bearer {seller['access_token']}"},
    )

    assert response.status_code == 200, response.text

    chats_data = response.json()

    assert len(chats_data) == 3

    listing_ids = {cd["listing_id"] for cd in chats_data}

    assert listing_ids == {
        listing_1["id"],
        listing_2["id"],
        listing_3["id"],
    }

    chat_ids = {cd["id"] for cd in chats_data}

    assert chat_ids == {
        chat_1["id"],
        chat_2["id"],
        chat_3["id"],
    }

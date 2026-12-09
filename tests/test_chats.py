from app.models.user import UserDB
from app.models.chat import ChatDB
from sqlalchemy import select
from fastapi import status
from app.models.listing import ListingDB, ListingCondition, ListingCategory
from tests.helpers import create_user_and_login, create_listing

def test_create_chat(client, session):
    # Create seller
    seller_data = {"username": "alice", "password": "abc", "email": "alice@gmail.com"}
    seller_response_data = create_user_and_login(client, seller_data)

    # Create listing
    listing_response_data = create_listing(client, seller_response_data["access_token"])

    # Create buyer
    buyer_data = {"username": "bob", "password": "abc", "email": "bob@gmail.com"}
    buyer_response_data = create_user_and_login(client, buyer_data)

    # Create chat
    response = client.post(
        f"/chats/{listing_response_data["id"]}",
        headers={"Authorization": f"Bearer {buyer_response_data["access_token"]}"},
    )

    assert response.status_code == 200

    chat_data = response.json()

    chat = session.scalars(select(ChatDB).where(ChatDB.id == chat_data["id"])).first()

    assert chat.listing_id == listing_response_data["id"]
    assert chat.buyer_id == buyer_response_data["id"]
    assert chat_data["messages"] == []

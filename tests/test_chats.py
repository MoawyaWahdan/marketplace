from app.models.chat import ChatDB
from sqlalchemy import select
from tests.helpers import (
    create_user_and_login,
    create_listing,
    create_chat_setup,
    create_chat,
    get_chat,
    get_chats,
)
from fastapi import status


def test_create_chat(client, session):
    seller, listing, buyer, chat = create_chat_setup(client)

    # Verify API response
    assert chat["listing_id"] == listing["id"]
    assert chat["buyer_id"] == buyer["id"]
    assert chat["messages"] == []

    # Verify database record
    chat = session.scalars(select(ChatDB).where(ChatDB.id == chat["id"])).one()

    assert chat.listing_id == listing["id"]
    assert chat.buyer_id == buyer["id"]


def test_create_chat_duplicate(client, session):

    _, listing, buyer, chat_1 = create_chat_setup(client)

    chat_2 = create_chat(client, listing["id"], buyer["access_token"])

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
    _, _, buyer, chat_1 = create_chat_setup(client)
    _, _, _, chat_2 = create_chat_setup(client, buyer=buyer)
    _, _, _, chat_3 = create_chat_setup(client, buyer=buyer)

    # Get buyer chats
    chats_data = get_chats(client, buyer["access_token"])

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
    seller, listing_1, _, chat_1 = create_chat_setup(client)
    _, listing_2, _, chat_2 = create_chat_setup(client, seller=seller)
    _, listing_3, _, chat_3 = create_chat_setup(client, seller=seller)

    # Get seller chats
    chats_data = get_chats(client, seller["access_token"])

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


def test_multiple_buyers_same_listing(client):
    seller, listing, buyer_1, chat_1 = create_chat_setup(client)
    _, _, buyer_2, chat_2 = create_chat_setup(client, seller=seller, listing=listing)

    assert chat_1["id"] != chat_2["id"]
    assert chat_1["listing_id"] == chat_2["listing_id"]

    # Get buyer 1 chats
    buyer_1_chats = get_chats(client, buyer_1["access_token"])

    assert len(buyer_1_chats) == 1
    assert buyer_1_chats[0]["id"] == chat_1["id"]

    # Get buyer 2 chats
    buyer_2_chats = get_chats(client, buyer_2["access_token"])

    assert len(buyer_2_chats) == 1
    assert buyer_2_chats[0]["id"] == chat_2["id"]

    # Get seller chats
    seller_chats_data = get_chats(client, seller["access_token"])

    assert len(seller_chats_data) == 2
    chat_ids = {cd["id"] for cd in seller_chats_data}

    assert chat_ids == {
        chat_1["id"],
        chat_2["id"],
    }


def test_seller_create_chat(client, session):
    # Create seller
    seller = create_user_and_login(client)

    # Create listing
    listing = create_listing(client, seller)

    # Seller creates chat
    create_chat(
        client, listing["id"], seller["access_token"], status.HTTP_400_BAD_REQUEST
    )

    chats = session.scalars(
        select(ChatDB).where(
            ChatDB.buyer_id == seller["id"],
            ChatDB.listing_id == listing["id"],
        )
    ).all()

    assert len(chats) == 0


def test_non_existing_listing(client, session):

    buyer = create_user_and_login(client)

    non_exist_listing_id = 1

    # Buyer creates chat
    create_chat(
        client, non_exist_listing_id, buyer["access_token"], status.HTTP_404_NOT_FOUND
    )

    chats = session.scalars(
        select(ChatDB).where(
            ChatDB.buyer_id == buyer["id"],
            ChatDB.listing_id == non_exist_listing_id,
        )
    ).all()

    assert len(chats) == 0


def test_unauthenticated_buyer_create_chat(client):
    # Create seller
    seller = create_user_and_login(client)

    # Create listing
    listing = create_listing(client, seller)

    # no token
    create_chat(
        client, listing["id"], expected_status_code=status.HTTP_401_UNAUTHORIZED
    )

    # invalid token
    create_chat(client, listing["id"], "invalid token", status.HTTP_401_UNAUTHORIZED)


def test_unauthenticated_buyer_get_chat(client):
    _, listing, _, _ = create_chat_setup(client)

    # GET specific chat: no token
    get_chat(client, listing["id"], expected_status_code=status.HTTP_401_UNAUTHORIZED)

    # GET specific chat: invalid token
    get_chat(client, listing["id"], "invalid token", status.HTTP_401_UNAUTHORIZED)

    # GET all chats: no token
    get_chats(client, expected_status_code=status.HTTP_401_UNAUTHORIZED)

    # GET all chats: invalid token
    get_chats(client, expected_status_code=status.HTTP_401_UNAUTHORIZED)

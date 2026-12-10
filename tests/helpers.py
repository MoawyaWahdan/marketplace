from app.models.listing import ListingCondition, ListingCategory


def create_user(client, user_data):
    response = client.post(
        "/users/",
        json={
            "username": user_data["username"],
            "password": user_data["password"],
            "email": user_data["email"],
        },
    )
    assert response.status_code == 200, response.text

    return response.json()


def login_user(client, username, password):

    response = client.post("/token", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    login_data = response.json()
    access_token = login_data["access_token"]
    return access_token


def create_user_and_login(client, user_data):
    response_data = create_user(client, user_data)
    access_token = login_user(client, user_data["username"], user_data["password"])
    response_data["access_token"] = access_token
    return response_data


def create_listing(client, access_token):

    response = client.post(
        "/listings/",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "title": "6x9 rug",
            "price": 99,
            "description": "Beautiful 6x9 rug",
            "condition": ListingCondition.NEW,
            "category": ListingCategory.HOME_ESSENTIALS,
        },
    )

    assert response.status_code == 200, response.text
    return response.json()


def create_chat(client):
    # Create seller
    seller_data = {
        "username": "alice",
        "password": "abc",
        "email": "alice@gmail.com",
    }
    seller = create_user_and_login(client, seller_data)

    # Create listing
    listing = create_listing(client, seller["access_token"])

    # Create buyer
    buyer_data = {
        "username": "bob",
        "password": "abc",
        "email": "bob@gmail.com",
    }
    buyer = create_user_and_login(client, buyer_data)

    # Create chat
    response = client.post(
        f"/chats/{listing['id']}",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
    )

    assert response.status_code == 200, response.text

    chat = response.json()

    return seller, listing, buyer, chat

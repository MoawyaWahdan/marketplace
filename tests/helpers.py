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
    assert response.status_code == 200

    return response.json()


def login_user(client, username, password):

    response = client.post("/token", data={"username": username, "password": password})
    assert response.status_code == 200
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

    assert response.status_code == 200
    return response.json()

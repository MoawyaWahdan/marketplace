from app.models.listing import ListingCondition, ListingCategory
import random
import string


def generate_random_string(min_length=5, max_length=20):

    length = random.randint(min_length, max_length)

    # Define the character pool (letters + numbers)
    characters = string.ascii_letters + string.digits

    random_string = "".join(random.choices(characters, k=length))

    return random_string


def generate_random_email(domain="gmail.com"):

    username = generate_random_string()

    return f"{username}@{domain}"


def generate_random_string_with_spaces(min_length=5, max_length=200):
    length = random.randint(min_length, max_length)
    non_space = string.ascii_letters + string.digits
    pool = non_space + " " * 20

    # Ensure it doesn't start or end with a space
    middle = "".join(random.choices(pool, k=length - 2))

    return random.choice(non_space) + middle + random.choice(non_space)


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
            "title": generate_random_string_with_spaces(5, 50),
            "price": random.randint(1, 1000),
            "description": generate_random_string_with_spaces(),
            "condition": random.choice(list(ListingCondition)),
            "category": random.choice(list(ListingCategory)),
        },
    )

    assert response.status_code == 200, response.text
    return response.json()


def create_chat(client, seller=None, listing=None, buyer=None):

    def generate_user_data():
        return {
            "username": generate_random_string(),
            "password": generate_random_string(),
            "email": generate_random_email(),
        }

    if seller is None:
        # Create seller
        seller_data = generate_user_data()

        seller = create_user_and_login(client, seller_data)

    if listing is None:
        # Create listing
        listing = (
            create_listing(client, seller["access_token"])
            if listing is None
            else listing
        )

    if buyer is None:
        # Create buyer
        buyer_data = generate_user_data()

        buyer = create_user_and_login(client, buyer_data)

    # Create chat
    response = client.post(
        f"/chats/{listing['id']}",
        headers={"Authorization": f"Bearer {buyer['access_token']}"},
    )

    assert response.status_code == 200, response.text

    chat = response.json()

    return seller, listing, buyer, chat

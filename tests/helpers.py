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

def generate_random_user():
        return {
            "username": generate_random_string(),
            "password": generate_random_string(),
            "email": generate_random_email(),
        }
    
def create_user(client, user_data=None, expected_status_code=200):

    if user_data is None:
        user_data = generate_random_user()
    
    response = client.post(
        "/users/",
        json={
            "username": user_data["username"],
            "password": user_data["password"],
            "email": user_data["email"],
        },
    )
    assert response.status_code == expected_status_code, response.text

    response_data = response.json()
    response_data["password"] = user_data["password"]
    return response_data


def login_user(client, username, password):

    response = client.post("/token", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    login_data = response.json()
    access_token = login_data["access_token"]
    return access_token


def create_user_and_login(client, user_data=None):
    user = create_user(client, user_data)
    access_token = login_user(client, user["username"], user["password"])
    user["access_token"] = access_token
    return user


def create_listing(client, seller):

    response = client.post(
        "/listings/",
        headers={"Authorization": f"Bearer {seller["access_token"]}"},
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


def create_chat_setup(client, seller=None, listing=None, buyer=None):


    if seller is None:
        # Create seller
        seller_data = generate_random_user()

        seller = create_user_and_login(client, seller_data)

    if listing is None:
        # Create listing
        listing = (
            create_listing(client, seller)
            if listing is None
            else listing
        )

    if buyer is None:
        # Create buyer
        buyer_data = generate_random_user()

        buyer = create_user_and_login(client, buyer_data)

    # Create chat
    chat = create_chat(client, listing['id'], buyer['access_token'])
 
    return seller, listing, buyer, chat


def send_message(client, chat_id, user_token=None, message=None, expected_status_code=200):

    if message is None:
        message = generate_random_string_with_spaces()

    headers = {}
    if user_token is not None:
        headers={"Authorization": f"Bearer {user_token}"}
    response = client.post(
        f"/chats/{chat_id}/messages",
        headers=headers,
        json={"content": message},
    )

    assert response.status_code == expected_status_code, response.text
    return response.json()

def get_messages(client, chat_id, user_token=None, expected_status_code=200):

    headers = {}
    if user_token is not None:
        headers={"Authorization": f"Bearer {user_token}"}
    response = client.get(
        f"/chats/{chat_id}/messages",
        headers=headers,
    )

    assert response.status_code == expected_status_code, response.text
    return response.json()


def create_chat(client, listing_id, user_token=None, expected_status_code=200):

    headers = {}
    if user_token is not None:
        headers["Authorization"] = f"Bearer {user_token}"

    response = client.post(
        f"/chats/{listing_id}",
        headers=headers,
    )

    assert response.status_code == expected_status_code, response.text

    return response.json()


def get_chat(client, listing_id, user_token=None, expected_status_code=200):
    headers = {}
    if user_token is not None:
        headers["Authorization"] = f"Bearer {user_token}"

    # GET specific chat: no token
    response = client.get(
        f"/chats/{listing_id}",
        headers=headers,
    )

    assert response.status_code == expected_status_code, response.text

    return response.json()

def get_chats(client, user_token=None, expected_status_code=200):
    headers = {}
    if user_token is not None:
        headers["Authorization"] = f"Bearer {user_token}"

    # GET specific chat: no token
    response = client.get(
        "/chats",
        headers=headers,
    )

    assert response.status_code == expected_status_code, response.text

    return response.json()
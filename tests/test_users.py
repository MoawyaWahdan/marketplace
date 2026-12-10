from app.models.user import UserDB
from sqlalchemy import select
from tests.helpers import create_user


def test_create_user(client, session):

    user_data = {"username": "alice", "password": "abc", "email": "alice@gmail.com"}

    response_data = create_user(client, user_data)

    assert response_data["username"] == user_data["username"]
    assert response_data["email"] == user_data["email"]

    db_user = session.scalars(
        select(UserDB).where(UserDB.username == user_data["username"])
    ).first()

    assert db_user is not None


def test_duplicate_username(client, session):

    # user 1
    user_data = {"username": "alice", "password": "abc", "email": "alice@gmail.com"}
    create_user(client, user_data)

    # user 2
    response = client.post(
        "/users/",
        json={
            "username": user_data["username"],
            "password": "newpass",
            "email": "new_email@gmail.com",
        },
    )

    assert response.status_code == 409, response.text
    assert "already exists" in response.json()["detail"]

    db_user = session.scalars(
        select(UserDB).where(UserDB.email == "new_email@gmail.com")
    ).first()

    assert db_user is None


def test_duplicate_email(client, session):
    user_1_data = {"username": "alice", "password": "abc", "email": "alice@gmail.com"}
    create_user(client, user_1_data)

    user_2_username = "new_username"
    response = client.post(
        "/users/",
        json={
            "username": user_2_username,
            "password": user_1_data["password"],
            "email": user_1_data["email"],
        },
    )

    assert response.status_code == 409, response.text
    assert "already exists" in response.json()["detail"]

    # original user still exists
    original_user = session.scalars(
        select(UserDB).where(UserDB.username == user_1_data["username"])
    ).first()
    assert original_user is not None

    new_user = session.scalars(
        select(UserDB).where(UserDB.username == user_2_username)
    ).first()
    assert new_user is None

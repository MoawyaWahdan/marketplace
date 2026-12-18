from app.models.user import UserDB
from sqlalchemy import select
from tests.helpers import create_user, generate_random_user
from fastapi import status


def test_create_user(client, session):

    user = generate_random_user()

    response_data = create_user(client, user)

    assert response_data["username"] == user["username"]
    assert response_data["email"] == user["email"]

    db_user = session.scalars(
        select(UserDB).where(UserDB.username == user["username"])
    ).first()

    assert db_user is not None


def test_duplicate_username(client, session):

    # user 1
    user1 = create_user(client)

    # user 2
    user2_response = create_user(
        client,
        {
            "username": user1["username"],
            "password": "newpass",
            "email": "new_email@gmail.com",
        },
        expected_status_code=status.HTTP_409_CONFLICT,
    )

    assert "already exists" in user2_response["detail"]

    db_user = session.scalars(
        select(UserDB).where(UserDB.email == "new_email@gmail.com")
    ).first()

    assert db_user is None


def test_duplicate_email(client, session):
    user1 = create_user(client)

    user_2_username = "new_username"

    user2_response = create_user(
        client,
        {
            "username": user_2_username,
            "password": user1["password"],
            "email": user1["email"],
        },
        expected_status_code=status.HTTP_409_CONFLICT,
    )

    assert "already exists" in user2_response["detail"]

    # original user still exists
    original_user = session.scalars(
        select(UserDB).where(UserDB.username == user1["username"])
    ).first()
    assert original_user is not None

    new_user = session.scalars(
        select(UserDB).where(UserDB.username == user_2_username)
    ).first()
    assert new_user is None

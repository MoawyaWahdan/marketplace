import pytest
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from app.main import app
from app.db.database import get_session, Base
import logging
from app.models.user import UserDB
from sqlalchemy import select
from tests.helpers import create_user, login_user

logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)

DATABASE_TEST_URL = os.getenv("DATABASE_TEST_URL")
if not DATABASE_TEST_URL:
    raise ValueError("DATABASE_TEST_URL is not set in environment variables")

engine = create_engine(DATABASE_TEST_URL, echo=False)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


Base.metadata.create_all(bind=engine)


def override_get_session():
    with SessionLocal() as db:
        yield db


app.dependency_overrides[get_session] = override_get_session


@pytest.fixture
def session():
    with SessionLocal() as db:
        yield db


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def user(client):

    user_data = {"username": "alice", "password": "abc", "email": "alice@gmail.com"}

    create_user(client, user_data)

    return user_data


@pytest.fixture
def logged_in_user(client):

    user_data = {"username": "alice", "password": "abc", "email": "alice@gmail.com"}

    create_user(client, user_data)

    access_token = login_user(client, user_data["username"], user_data["password"])

    user_data["access_token"] = access_token

    return user_data

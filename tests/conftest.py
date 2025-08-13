import pytest
import random
from app.main import users
from typing import Tuple

@pytest.fixture
def valid_user() -> Tuple[str, str]:
    username = random.choice(list(users.keys()))
    password = users[username]
    return username, password

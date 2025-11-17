import pytest

from pytest_factoryboy import register
from .tests.factories import TrackedObjectFactory, UserFactory

register(TrackedObjectFactory)

register(UserFactory)

@pytest.fixture
def new_user1(db, user_factory):
    user = user_factory.create()
    return user

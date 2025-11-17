import pytest
from aviation.tests.factories import UserFactory, ClientFactory, ClientProfileFactory, CollaborationFactory, \
    CategoryFactory, CategoryGroupFactory, TrackedObjectFactory

@pytest.mark.django_db
def test_user_creation():
    user = UserFactory()
    assert user.username
    assert user.email
    assert user.password

@pytest.mark.django_db
def test_client_creation():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    client = ClientFactory()
    assert client.name
    assert client.slug
    assert client.date_created
    assert client.owner

@pytest.mark.django_db
def test_client_profile_creation():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    client_profile = ClientProfileFactory()
    assert client_profile.user
    assert client_profile.client
    assert client_profile.active

@pytest.mark.django_db
def test_category_creation():
    category = CategoryFactory()
    assert category.name
    assert category.slug

@pytest.mark.django_db
def test_category_group_creation():
    category_group = CategoryGroupFactory()
    assert category_group.name

@pytest.mark.django_db
def test_tracked_object_creation():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    tracked_object = TrackedObjectFactory()
    assert tracked_object.title
    assert tracked_object.tracked_slug
    assert tracked_object.client
    assert tracked_object.created_by
    assert tracked_object.date_added
    assert tracked_object.category
    assert tracked_object.date_purchased
    assert tracked_object.purchase_price
    assert tracked_object.date_sold
    assert tracked_object.sale_price
    assert tracked_object.location
    assert tracked_object.start_date
    assert tracked_object.end_date
    assert tracked_object.distance
    assert tracked_object.engine_hours
    assert tracked_object.description
    assert tracked_object.tail_number
    assert tracked_object.serial_number
    assert tracked_object.make
    assert tracked_object.model
    assert tracked_object.carrying_capacity
    assert tracked_object.fuel_capacity
    assert tracked_object.rate
    assert tracked_object.rank
    assert tracked_object.fuel_burned
    assert tracked_object.collaborate_owner
    assert tracked_object.assigned
    assert tracked_object.assigned_deadline

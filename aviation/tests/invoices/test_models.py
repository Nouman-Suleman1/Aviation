import pytest
from aviation.tests.factories import UserFactory, ClientFactory, ClientProfileFactory, CollaborationFactory, \
    CategoryFactory, CategoryGroupFactory, TrackedObjectFactory, InvoiceFactory
from aviation.apps.invoices.models import Invoice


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
def test_invoice_add():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    invoice = InvoiceFactory()
    assert invoice.number is not None

@pytest.mark.django_db
def test_invoice_save():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    invoice = InvoiceFactory()
    initial_number = invoice.number
    invoice.number = '1234'
    invoice.save()
    assert invoice.number == '1234'

@pytest.mark.django_db
def test_invoice_delete():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    invoice_new = InvoiceFactory()
    invoice_id = invoice_new.id
    invoice_new.delete()
    with pytest.raises(Invoice.DoesNotExist):
        Invoice.objects.get(id=invoice_id)

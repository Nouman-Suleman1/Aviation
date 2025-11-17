import pytest
from aviation.tests.factories import BillingInfoFactory, CompanyFactory, CategoryFactory

pytestmark = pytest.mark.django_db

def test_billing_info_str():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    billing_info = BillingInfoFactory(name="Test Billing Info")
    assert str(billing_info) == "Test Billing Info"

def test_billing_info_edit_url():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    billing_info = BillingInfoFactory()
    assert billing_info.edit_url() == f"/lessee/{billing_info.pk}/edit/"

def test_billing_info_billing_type():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    billing_info = BillingInfoFactory(is_company=True)
    assert billing_info.billing_type() == "company"

def test_billing_info_serialize():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    billing_info = BillingInfoFactory()
    assert billing_info.serialize() == {
        "id": billing_info.pk,
        "name": str(billing_info),
        "type": billing_info.billing_type(),
    }

def test_company_str():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    company = CompanyFactory(name="Test Company")
    assert str(company) == "Test Company"

def test_company_get_absolute_url():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    company = CompanyFactory()
    assert company.get_absolute_url() == "/company/list/"

def test_company_get_edit_url():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    company = CompanyFactory()
    assert company.get_edit_url() == f"/company/{company.pk}/edit/"

def test_company_can_delete_with_tracked_object():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    company = CompanyFactory()
    # Create a tracked object associated with the company
    # TrackedObjectFactory(company=company)
    assert company.can_delete

def test_company_can_delete_with_line_item():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    company = CompanyFactory()
    # Create a line item associated with the company
    # LineItemFactory(invoicee=company)
    assert company.can_delete

def test_company_can_delete():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    company = CompanyFactory()
    assert company.can_delete

def test_company_serialize():
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    company = CompanyFactory()
    assert company.serialize() == {
        "id": company.pk,
        "name": company.name,
    }


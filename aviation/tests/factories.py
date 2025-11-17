import factory
from factory import LazyAttribute, SubFactory, RelatedFactory
from factory.django import DjangoModelFactory
from faker import Faker

fake = Faker()

from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from aviation.apps.core.models import ProfileBase
from aviation.apps.account.models import Client, PermissionModel, ClientProfile
from aviation.apps.collaborate.models import Collaboration
from aviation.apps.track.models import TrackedObject, BaseCategoryFields, Category, CategoryGroup
from aviation.apps.enterprise.models import AbstractPaymentTerms, AbstractBillingInfo, BillingInfo, Company
from aviation.apps.financial.models import Transaction, LineItem
from aviation.apps.invoices.models import Invoice

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"{fake.name()}-{n}")
    email = LazyAttribute(lambda _: fake.email())
    password = LazyAttribute(lambda _: fake.password())

class ProfileBaseFactory(DjangoModelFactory):
    class Meta:
        model = ProfileBase

    phone = LazyAttribute(lambda _: fake.phone_number())
    timezone = LazyAttribute(lambda _: fake.timezone())

class PermissionModelFactory(DjangoModelFactory):
    class Meta:
        model = PermissionModel

class BaseCategoryFieldsFactory(DjangoModelFactory):
    class Meta:
        model = BaseCategoryFields

class CategoryFactory(BaseCategoryFieldsFactory):
    class Meta:
        model = Category

    name = LazyAttribute(lambda _: fake.word())
    slug = factory.Sequence(lambda n: f"{fake.slug()}-{n}")
    top_category = True

    @classmethod
    def create_trip_category(cls, slug='trip'):
        return cls.create(slug=slug)

class CategoryGroupFactory(DjangoModelFactory):
    class Meta:
        model = CategoryGroup

    name = factory.Sequence(lambda n: f"{fake.word()}-{n}")

    @factory.post_generation
    def categories(self, create, extracted, **kwargs):
        if not create:
            return

        if extracted:
            for category in extracted:
                self.categories.add(category)
        else:
            self.categories.add(CategoryFactory())

class ClientFactory(DjangoModelFactory):
    class Meta:
        model = Client

    name = LazyAttribute(lambda _: fake.name())
    slug = factory.Sequence(lambda n: f"{fake.slug()}-{n}")
    date_created = LazyAttribute(lambda _: fake.date_time())
    owner = SubFactory(UserFactory)
    category_group = SubFactory(CategoryGroupFactory)

class ClientProfileFactory(PermissionModelFactory, ProfileBaseFactory):
    class Meta:
        model = ClientProfile

    user = SubFactory(UserFactory)
    client = SubFactory(ClientFactory)
    email = LazyAttribute(lambda _: fake.email())
    first_name = LazyAttribute(lambda _: fake.first_name())
    last_name = LazyAttribute(lambda _: fake.last_name())

class CollaborationFactory(DjangoModelFactory):
    class Meta:
        model = Collaboration

    collaborate_owner = SubFactory(ClientProfileFactory)
    assigned = SubFactory(ClientProfileFactory)
    assigned_deadline = LazyAttribute(lambda _: fake.date())

class TrackedObjectFactory(CollaborationFactory):
    class Meta:
        model = TrackedObject

    title = LazyAttribute(lambda _: fake.word())
    tracked_slug = LazyAttribute(lambda _: fake.slug())
    client = SubFactory(ClientFactory)
    created_by = SubFactory(ClientProfileFactory)
    date_added = LazyAttribute(lambda _: fake.date_time_this_decade(before_now=True, after_now=False))
    category = SubFactory(CategoryFactory)
    date_purchased = LazyAttribute(lambda _: fake.date_time_this_decade(before_now=True, after_now=False))
    purchase_price = LazyAttribute(lambda _: fake.random_number(digits=5))
    date_sold = LazyAttribute(lambda _: fake.date_time_this_decade(before_now=True, after_now=False))
    sale_price = LazyAttribute(lambda _: fake.random_number(digits=5))
    location = LazyAttribute(lambda _: fake.city())
    start_date = LazyAttribute(lambda _: fake.date_time_this_decade(before_now=True, after_now=False))
    end_date = LazyAttribute(lambda _: fake.date_time_this_decade(before_now=True, after_now=False))
    start_location = None
    end_location = None
    distance = LazyAttribute(lambda _: fake.random_number(digits=4))
    engine_hours = LazyAttribute(lambda _: fake.random_number(digits=4))
    description = LazyAttribute(lambda _: fake.text())
    tail_number = LazyAttribute(lambda _: fake.word())
    serial_number = LazyAttribute(lambda _: fake.word())
    asset_used = None
    make = LazyAttribute(lambda _: fake.word())
    model = LazyAttribute(lambda _: fake.word())
    carrying_capacity = LazyAttribute(lambda _: fake.random_number(digits=5))
    fuel_capacity = LazyAttribute(lambda _: fake.random_number(digits=4))
    rate = LazyAttribute(lambda _: fake.random_number(digits=3))
    owner = None
    invoicee = None
    rank = LazyAttribute(lambda _: fake.random_number(digits=2))
    fuel_burned = LazyAttribute(lambda _: fake.random_number(digits=4))
    code = LazyAttribute(lambda _: fake.word())

    @factory.post_generation
    def pilots(self, create, extracted, **kwargs):
        if not create:
            return

        if extracted:
            for pilot in extracted:
                self.pilots.add(pilot)

    @factory.post_generation
    def passengers(self, create, extracted, **kwargs):
        if not create:
            return

        if extracted:
            for passenger in extracted:
                self.passengers.add(passenger)

    non_client_passengers = ""

    @factory.post_generation
    def discussions(self, create, extracted, **kwargs):
        if not create:
            return

        if extracted:
            for discussion in extracted:
                self.discussions.add(discussion)

    @factory.post_generation
    def children(self, create, extracted, **kwargs):
        if not create:
            return

        if extracted:
            for child in extracted:
                child.parent = self
                child.save()

class ContentTypeFactory(DjangoModelFactory):
    class Meta:
        model = ContentType

    app_label = 'enterprise'
    model = 'BillingInfo'

class AbstractPaymentTermsFactory(DjangoModelFactory):
    class Meta:
        model = AbstractPaymentTerms
        abstract = True

    payment_terms = LazyAttribute(lambda _: fake.random_element(elements=[
            AbstractPaymentTerms.RECEIPT,
            AbstractPaymentTerms.NET_15,
            AbstractPaymentTerms.NET_30,
            AbstractPaymentTerms.NET_45,
            AbstractPaymentTerms.NET_60,
            AbstractPaymentTerms.SELECT_DATE,
        ])
    )

class AbstractBillingInfoFactory(AbstractPaymentTermsFactory):
    class Meta:
        model = AbstractBillingInfo
        abstract = True

    billing_email = LazyAttribute(lambda _: fake.email())
    billing_cc_email = LazyAttribute(lambda _: fake.email())
    billing_address = LazyAttribute(lambda _: fake.address())
    remittance_email = LazyAttribute(lambda _: fake.email())
    remittance_address = LazyAttribute(lambda _: fake.address())
    remittance_instructions = LazyAttribute(lambda _: fake.text())
    signature = LazyAttribute(lambda _: fake.text())

class BillingInfoFactory(AbstractBillingInfoFactory):
    class Meta:
        model = BillingInfo

    name = LazyAttribute(lambda _: fake.name())
    client = SubFactory(ClientFactory)
    content_type = factory.SubFactory(ContentTypeFactory)
    object_id = factory.Sequence(lambda n: n)
    is_company = LazyAttribute(lambda _: fake.boolean())

class CompanyFactory(DjangoModelFactory):
    class Meta:
        model = Company

    client = SubFactory(ClientFactory)
    name = LazyAttribute(lambda _: fake.company())
    active = LazyAttribute(lambda _: fake.boolean())

class InvoiceFactory(DjangoModelFactory):
    class Meta:
        model = Invoice

    client = factory.SubFactory(ClientFactory)
    number = LazyAttribute(lambda _: fake.random_number(digits=2))
    billing_from = SubFactory(BillingInfoFactory)
    date_send = LazyAttribute(lambda _: fake.date_time_this_month(before_now=True, after_now=False))
    description = LazyAttribute(lambda _: fake.text())

# signals.py


from django.core.management import call_command
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _

from aviation.apps.companies import models as company_models
from aviation.apps.account import models as account_models
from aviation.apps.account import utils as account_utils
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.track import models as track_models


@receiver(post_save, sender=account_models.Client)
def client_created(sender, instance, created, **kwargs):
    if created:
        client = instance
        create_initial_objects(client)


def create_initial_objects(client):
    """Create initial objects for a Client"""
    company = _create_client_company(client)
    _create_company_financial_accounts(company)
    _create_company_aircraft(company)
    _create_client_categories(client)


def _create_client_company(client):
    """Create a Company associated with `client`"""
    company = enterprise_models.Company.objects.create(
        name=client.name,
        client=client
    )
    account_utils.create_billinginfo_record(company, is_company=True)
    return company


def _create_company_financial_accounts(company):
    """Create basic financial accounts for `company`"""
    client = company.client
    for account_data in company_models.INITIAL_ACCOUNTS:
        client.accounts.create(
            title=_(account_data['title']),
            account_type=account_data['account_type'],
            company=company
        )


def _create_company_aircraft(company):
    """Create aircraft for `company`"""
    try:
        category = track_models.Category.objects.get(slug='aircraft')
    except track_models.Category.DoesNotExist:
        category = track_models.Category.objects.create(slug='aircraft')
    track_models.TrackedObject.objects.create(
        client=company.client,
        title=_('My Aircraft'),
        category=category,
        tail_number='N12345',
        make='Vought',
        model='F-8A Crusader',
        owner=company,
    )


def _create_client_categories(client):
    """Create default categories for client"""
    call_command('create_default_categories', client.slug, save=True)

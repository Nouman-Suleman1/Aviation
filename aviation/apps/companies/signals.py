from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _

from . import models
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.financial import models as financial_models


@receiver(post_save, sender=enterprise_models.Company)
def company_created(sender, instance, created, **kwargs):
    if created:
        create_initial_objects(instance)


def create_initial_objects(company):
    """Create initial objects for a Company"""
    _create_hidden_accounts(company)


def _create_hidden_accounts(company):
    """Create AR and AP accounts for `company`"""
    initial = [
        {'title': models.DEFAULT_ACCOUNTS_PAYABLE_TITLE,
         'account_type': financial_models.Account.PAYABLE_TYPE},
        {'title': models.DEFAULT_ACCOUNTS_RECEIVABLE_TITLE,
         'account_type': financial_models.Account.RECEIVABLE_TYPE},
    ]
    client = company.client
    for account_data in initial:
        client.accounts.create(
            title=_(account_data['title']),
            account_type=account_data['account_type'],
            company=company
        )

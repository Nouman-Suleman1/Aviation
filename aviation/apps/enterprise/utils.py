"""
Utility functions for the companies app.
"""
from decimal import Decimal
from django.urls import reverse
from django.db.models import Sum
from aviation.apps.financial import models, utils
from aviation.apps.core.utils import Info


class AccountInfo(object):
    """
    A composition class providing access to balance sheet account functions
    (and urls).
    """

    def __init__(self, account):
        if account.account_type not in [models.Account.BANK_TYPE,
                                        models.Account.RECEIVABLE_TYPE,
                                        models.Account.OTHER_ASSET_TYPE,
                                        models.Account.PAYABLE_TYPE,
                                        models.Account.CREDIT_CARD_TYPE,
                                        models.Account.OTHER_LIABILITY_TYPE,
                                        models.Account.EQUITY_TYPE,
                                        ]:
            raise RuntimeError('Account type "%s"'
                               ' is not valid for AccountInfo ttag.' %
                               account.account_type)
        self.account = account

    @property
    def edit_url(self):
        return reverse('companies-edit-account', kwargs={'pk': self.account.pk})

    def balance(self):
        qs = models.LineItem.objects.filter(account=self.account)
        credit = list((
                          qs.filter(amount__gt=0).aggregate(Sum('amount'))
                      ).values())[0] or Decimal("0")
        debit = list((
                         qs.filter(amount__lt=0).aggregate(Sum('amount'))
                     ).values())[0] or Decimal("0")

        if self.account.is_asset():
            return credit + debit
        return -(credit + debit)


def _get_accounts(company, account_type_list):
    qs = (models.Account.objects
          .for_client(company.client)
          .filter(company=company,
                  account_type__in=account_type_list)
          .extra(select={
        'lower_title': 'lower("financial_account"."title")'})
          .order_by('lower_title')
          )
    return utils.setup_account_depth(utils.get_accounts(qs))


def get_coa_accounts(company):
    context = {}
    for key, account_type_list in {
        'assets': [
            models.Account.BANK_TYPE,
            models.Account.RECEIVABLE_TYPE,
            models.Account.OTHER_ASSET_TYPE,
        ],
        'liabilities': [
            models.Account.PAYABLE_TYPE,
            models.Account.CREDIT_CARD_TYPE,
            models.Account.OTHER_LIABILITY_TYPE,
        ],
        'equities': [
            models.Account.EQUITY_TYPE,
        ],
    }.items():
        context[key] = _get_accounts(company, account_type_list)
    return context


class BillingInfoInfo(Info):
    """

    """
    url_key = 'billinginfo-%s'

    @staticmethod
    def match(obj):
        from aviation.apps.enterprise.models import BillingInfo
        return isinstance(obj, BillingInfo)

    def __unicode__(self):
        """
        Used instead of the models ``__unicode__`` method.
        """
        return str(self.obj)

    def __str__(self):
        """
        Used instead of the models ``__unicode__`` method.
        """
        return str(self.obj)

    def edit_url(self):
        if self.obj.is_company:
            return self.construct_url('edit-company')

        return self.construct_url('edit-person')

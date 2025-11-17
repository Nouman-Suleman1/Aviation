from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from aviation.apps.account import models as account_models
from aviation.apps.core.utils import date_format
from aviation.apps.financial import models as financial_models
from aviation.apps.extservices import managers
from jsonfield import JSONField


class ServiceCredential(models.Model):
    """
    A service used by a client to authenticate
    with an external system.
    """
    YODLEE = 'yodlee'
    SERVICES = (
        (YODLEE, _('Yodlee')),
    )

    username = models.CharField(
        _('Username'), max_length=200)
    password = models.CharField(
        _('Password'), max_length=200)
    service = models.CharField(
        _('Service'), max_length=30, choices=SERVICES,
        blank=True, null=True)

    profile = models.ForeignKey(account_models.ClientProfile, on_delete=models.PROTECT)

    def __unicode__(self):
        return '{}\'s {} credential'.format(self.profile, self.service)

    def __str__(self):
        return '{}\'s {} credential'.format(self.profile, self.service)


class ServiceAccount(models.Model):
    """
    An account, imported from an external service,
    that is related to an "Account" in the awarnys core system.

    financial_account_number: Value used by the bank
        to uniquely identify your card/account (IE, credit card number).

    service_account_identifier: Unique identifer between external service account
        and financial account (IE, item_id).

    service_account_number: Unique identifier between external service account
        and related transactions (IE, item_account_id).

    profile: User to associate transactions to particular Awarnys account.
    """
    financial_account_number = models.CharField(max_length=200,
        blank=True, null=True)
    service_account_identifier = models.CharField(max_length=200,
        blank=True, null=True)
    service_account_number = models.CharField(max_length=200,
        blank=True, null=True)
    profile = models.ForeignKey(account_models.ClientProfile,
        blank=True, null=True, on_delete=models.PROTECT)
    account = models.ForeignKey(financial_models.Account,
        blank=True, null=True,
        related_name='account_profile', on_delete=models.PROTECT)
    active = models.BooleanField(_('active'), default=True)
    date_created = models.DateTimeField(default=timezone.now)
    date_updated = models.DateTimeField(blank=True, null=True)
    metadata = JSONField(blank=True, null=True)

    objects = managers.ServiceAccountManager()

    def __unicode__(self):
        return 'Account: {} (#{}, acct #{}) for: {}'.format(self.account,
            self.service_account_number, self.financial_account_number,
            self.profile)

    def __str__(self):
        return 'Account: {} (#{}, acct #{}) for: {}'.format(self.account,
            self.service_account_number, self.financial_account_number,
            self.profile)

    def serialize(self):
        return {
            'financial_account_number': self.financial_account_number,
            'service_account_identifier': self.service_account_identifier,
            'service_account_number': self.service_account_number,
            'profile': self.profile.serialize(),
            'account': self.account.serialize(),
            'date_created': date_format(self.date_created),
            'date_updated': date_format(self.date_updated),
            'metadata': self.metadata,
        }

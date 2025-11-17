"""
Financial related models.
"""
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from aviation.apps.collaborate import models as collaborate_models
from aviation.apps.financial import managers, validators
from aviation.apps.core import utils as core_utils
from aviation.apps.account import models as account_models


class Account(models.Model):

    """
    One of several types of Account:
      Asset
        Bank
        Receivable7
        Other Asset
      Liability
        Credit Card
        Payable
      Equity
      Income
      Expense

    An Account may be a sub-account to some other Account.
    """

    title = models.CharField(max_length=100)

    BANK_TYPE = 'B'
    RECEIVABLE_TYPE = 'R'
    OTHER_ASSET_TYPE = 'O'
    PAYABLE_TYPE = 'P'
    CREDIT_CARD_TYPE = 'C'
    OTHER_LIABILITY_TYPE = 'L'
    EQUITY_TYPE = 'Q'
    INCOME_TYPE = 'I'
    EXPENSE_TYPE = 'E'
    ACCOUNT_TYPES = (
        (BANK_TYPE, _('Bank')),
        (RECEIVABLE_TYPE, _('Receivable')),
        (OTHER_ASSET_TYPE, _('Other Asset')),
        (PAYABLE_TYPE, _('Payable')),
        (CREDIT_CARD_TYPE, _('Credit Card')),
        (OTHER_LIABILITY_TYPE, _('Other Liability')),
        (EQUITY_TYPE, _('Equity')),
        (INCOME_TYPE, _('Income')),
        (EXPENSE_TYPE, _('Expense')),
    )
    account_type = models.CharField(
        max_length=1, choices=ACCOUNT_TYPES, blank=False, db_index=True)
    client = models.ForeignKey(account_models.Client, related_name='accounts', on_delete=models.PROTECT)
    # Company is not used for expense or income accounts.
    company = models.ForeignKey(
        'enterprise.Company', related_name='accounts', blank=True, null=True, on_delete=models.PROTECT)
    parent = models.ForeignKey(
        'self', blank=True, null=True, related_name='children', on_delete=models.PROTECT)
    categories = models.ManyToManyField(
        'track.Category', verbose_name="categories", blank=True,
        related_name='accounts')
    active = models.BooleanField(default=True)
    description = models.TextField(_('Description'), blank=True)

    objects = managers.AccountQuerySet().as_manager()

    class Meta:
        app_label = 'financial'
        ordering = ['title']

    def __init__(self, *args, **kwargs):
        super(Account, self).__init__(*args, **kwargs)
        self._active = self.active

    def __unicode__(self):
        return '%s' % (self.title)

    def __str__(self):
        return '%s' % (self.title)

    def full_title(self):
        if self.parent:
            return '{} - {}'.format(self.parent.full_title(), self.title)
        return str(self)

    def ancestor(self):
        if self.parent:
            return self.parent.ancestor()
        return self

    def descendants(self, include_self=False):
        """
        Return all descendants of this account.
        """
        if include_self:
            yield self
        for child in self.children.iterator():
            for descendant in child.descendants(include_self=True):
                yield descendant

    def valid_parents(self):
        """
        Return queryset of valid "parent" Accounts.

        Return all Accounts which can be a parent account
        to this account.
        """
        if not self.client_id:
            return Account.objects.none()
        qs = Account.objects.for_client(self.client).active()
        if self.company:
            qs = qs.filter(company=self.company)
        if self.account_type:
            qs = qs.filter(account_type=self.account_type)
        if self.pk:
            # Exclude this account, and all descendants.
            qs = qs.exclude(pk__in=[descendant.pk for descendant in
                                    self.descendants(include_self=True)])
        return qs

    def is_asset(self):
        return self.account_type in [self.BANK_TYPE,
                                     self.RECEIVABLE_TYPE,
                                     self.OTHER_ASSET_TYPE,
                                     ]

    def is_equity(self):
        return self.account_type in [self.EQUITY_TYPE]

    def is_income_expense(self):
        return self.account_type in [self.INCOME_TYPE, self.EXPENSE_TYPE]

    def is_bank_or_creditcard(self):
        return self.account_type in [self.BANK_TYPE, self.CREDIT_CARD_TYPE]

    def is_payable_or_receivable(self):
        return self.account_type in [self.PAYABLE_TYPE, self.RECEIVABLE_TYPE]

    def is_receivable(self):
        return self.account_type in [self.RECEIVABLE_TYPE]

    def get_account_type(self):
        for type in self.ACCOUNT_TYPES:
            if type[0] == self.account_type:
                return type[1]
        return None

    def revoke_permissions(self, profile):
        """
        Return list of permissions revoked for ``profile``.

        Returns a list of permissions which are revoked
        for this transaction for this profile.
        """
        assert isinstance(profile, account_models.ClientProfile)
        perms = []
        lineitems = self.lineitem_set.exists()
        if self.children.exists() or lineitems:
            perms.extend(['delete'])
        return perms

    def save(self, *args, **kwargs):
        """
        Save account.

        If this account is marked inactive, set all children inactive too.
        """
        # Don't allow a child to be marked active if the parent isn't.
        if self.active and self.parent and not self.parent.active:
            return self

        obj = super(Account, self).save(*args, **kwargs)
        if self._active and not self.active:
            # Can't do this as an update, because we want to recursively set
            # all children to inactive.
            for account in self.children.all():
                account.active = False
                account.save()
            self._active = self.active
        return obj

    @property
    def can_delete(self):
        """
        Return True if Account can be deleted.

        If Account is used in any line items or
        has any sub-accounts, it cannot be deleted.
        """
        if not self.id:
            return False

        # Get any associated expenses
        lineitems = self.lineitem_set.all()
        if lineitems:
            return False

        # check children of this account
        for account in self.children.all():
            if not account.can_delete:
                return False

        # Make sure the Company would have at least one Payable account
        # remaining
        if self.account_type == Account.PAYABLE_TYPE:
            other_company_payable_accounts = (self.company.accounts
                .filter(account_type=Account.PAYABLE_TYPE)
                .exclude(pk=self.pk))
            if not other_company_payable_accounts.count():
                return False

        return True

    def serialize(self):
        """Serialize the Account instance."""
        return {
            'id': self.id,
            'title': self.full_title(),
            'type': self.get_account_type_display(),
        }


class Transaction(collaborate_models.Collaboration):

    """
    Base model for financial transactions between Accounts.
    """

    amount = models.DecimalField(max_digits=22, decimal_places=5, blank=True,
                                 null=True, db_index=True)

    COLLECTION = 'C'
    BILL_TYPE = 'B'   # aka: Invoice
    INVOICE = 'H'
    TRANSFER_TYPE = 'T'
    REMITTANCE = 'P'
    EXPENSE_TYPE = 'E'
    INITIAL_TYPE = 'I'
    TRANSACTION_TYPES = (
        (EXPENSE_TYPE, _('Expense')),
        (COLLECTION, _('Collection')),
        (INVOICE, _('Invoice')),
        (REMITTANCE, _('Remittance')),
        (BILL_TYPE, _('Bill')),
        (TRANSFER_TYPE, _('Transfer')),
        (INITIAL_TYPE, _('Initial Balance')))
    transaction_type = models.CharField(
        max_length=1, choices=TRANSACTION_TYPES,
        default=EXPENSE_TYPE, db_index=True)
    date_transacted = models.DateField(null=True, blank=True)
    posted = models.BooleanField(default=False)
    # When `posted` is False no field is required. This is equivalent
    # to a transaction not "on the books".
    # When `posted` is True, all line items must have both
    # account and amount.

    objects = managers.TransactionQuerySet().as_manager()

    class Meta:
        app_label = 'financial'
        ordering = ('-date_transacted',)

    def __unicode__(self):
        return '%s %s %.2f' % (self.get_transaction_type_display(),
                                self.date_transacted,
                                self.amount or 0)

    def __str__(self):
        return '%s %s %.2f' % (self.get_transaction_type_display(),
                                self.date_transacted,
                                self.amount or 0)

    def lineitems_aggregate(self):
        """
        Return aggregate of line item amounts.
        """
        if not self.pk:
            return 0
        return list(self.lineitems.aggregate(models.Sum('amount')).values())[0] or 0

    def is_empty(self, obj, field, exclude=None):
        """
        Return True if ``field`` is empty/blank but should be set.
        """
        exclude = exclude or ()
        value = getattr(obj, field.attname)
        if field.name in exclude or isinstance(field, models.AutoField):
            return
        if isinstance(field, (models.CharField, models.TextField))\
                and not field.blank and not value:
            return True
        if not field.null and value is None:
            return True

    def post(self):
        """
        Mark transaction as posted (on the books).

        If line item amount aggregate is balanced, mark
        transaction as on-the-books.

        Return True if transaction is posted, False otherwise.
        """
        posted = False
        missing_account = False
        # Check that there are line items and they zero balance.
        lineitems = self.lineitems.all()

        if lineitems:
            for lineitem in lineitems:
                if lineitem.account is None and lineitem.amount < 0:
                    missing_account = True
                    break
            if not missing_account:
                aggregate = lineitems.aggregate(total=models.Sum('amount'))
                if aggregate['total'] == 0 or aggregate['total'] == None:
                    self.posted = True
                    self.save()
                    posted = True
        return posted

    post.alters_data = True

    @property
    def is_posted(self):
        return self.posted

    def serialize(self):
        """Serialize the Transaction instance."""
        return {
            'id': self.pk,
            'amount': self.amount,
        }


class LineItem(models.Model):
    class Meta:
        app_label = 'financial'

    """
    Credits or debits an Account as part of a transaction.

    Contains meta-data about what, when, and where an expense
    occurred, and who (if anyone) should be invoiced.
    """

    tracked_object = models.ForeignKey('track.TrackedObject',
                                       blank=True, null=True, on_delete=models.SET_NULL)
    invoicee = models.ForeignKey('enterprise.BillingInfo',
                                 blank=True, null=True, on_delete=models.PROTECT)
    description = models.TextField(blank=True)
    location = models.ForeignKey(core_utils.get_location_model_applabel(),
                                 blank=True, null=True, on_delete=models.PROTECT)
    date = models.DateField(blank=True, null=True)

    # These two fields used for creating a rate-based Charge transaction
    charge_rate = models.DecimalField(
        max_digits=22, decimal_places=5, blank=True, null=True,
        validators=[validators.not_zero, validators.above_zero])
    charge_units = models.DecimalField(
        max_digits=22, decimal_places=5, blank=True, null=True,
        validators=[validators.not_zero, validators.above_zero],
        default=1)

    transaction = models.ForeignKey(Transaction, related_name='lineitems', on_delete=models.CASCADE)

    account = models.ForeignKey(Account, blank=True, null=True, on_delete=models.PROTECT)
    amount = models.DecimalField(
        max_digits=22, decimal_places=5,
        blank=True, null=True)

    last_modified = models.DateTimeField(default=timezone.now)

    attachments = GenericRelation('attachmentsform.Attachment')

    objects = managers.LineItemManager()

    def __unicode__(self):
        return '%s' % (self.description)

    def __str__(self):
        return '%s' % (self.description)

    def get_tracked_object(self):
        """
        Return serialized representation
        of line item's associated tracked object.
        """
        association = {}
        if self.tracked_object:
            title = str(core_utils.info(self.tracked_object))
            slug = self.tracked_object.category.slug

            association['id'] = self.tracked_object.id
            association['title'] = title
            association['type'] = slug
            if slug == 'leg':
                association['parent_id'] = self.tracked_object.parent.id
        return association

    def serialize(self):
        """Serialize the LineItem instance."""
        account = self.account.serialize() if self.account else {}
        charge_units = float(self.charge_units) if self.charge_units else None
        invoicee = self.invoicee.serialize() if self.invoicee else {}
        location = self.location.serialize() if self.location else {}
        data = {
            'id': self.pk,
            'amount': self.amount,
            'category': account,
            'charge_units': charge_units,
            'description': self.description,
            'date': self.date,
            'invoicee': invoicee,
            'location': location,
            'association': self.get_tracked_object(),
            'attachments': [attachment.serialize()
                            for attachment in self.attachments.all()]
        }
        return data

    def save(self, *args, **kwargs):
        """
        Ensure required fields are set for posted transactions.

        Sanity check that required fields are filled in for
        lineitems linked to a posted transaction.
        """

        # to compensate for a negative transaction that gets passed in
        # (as sort of a ledger balance from what it looks like)
        if self.transaction.amount is not None and self.transaction.amount < 0:
            return

        if self.transaction.is_posted:
            for field in ('account', 'amount'):
                if getattr(self, field) is None:
                    raise ValueError(
                        "{} is a required field for posted "
                        "transactions".format(field))
        return super(LineItem, self).save(*args, **kwargs)

"""
Invoicing models.
"""
import datetime
from decimal import Decimal

from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.db.models import Max
from django.utils import timezone
from django.utils.translation import gettext, gettext_lazy as _

from aviation.apps.invoices import managers
from aviation.apps.account.models import Client, ClientProfile
from aviation.apps.collaborate import models as collaborate_models
from aviation.apps.core.utils import info, date_format
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.financial.models import Transaction, LineItem
from aviation.apps.track.models import TrackedObject


class Invoice(enterprise_models.AbstractBillingInfo,
              collaborate_models.Collaboration):
    """
    Invoice model.

    Note: Client is on this model for performance reasons. The lookups
          required to display a list of invoices for a particular client
          would be pretty taxing on the DB server. It's easy to make sure
          to pass in `Client` on a new invoice, and as a bonus, doing lookups
          are now going to be really easy!
    """
    client = models.ForeignKey(Client, related_name='%(class)ss', on_delete=models.PROTECT)
    number = models.PositiveIntegerField(_('number'))
    billing_from = models.ForeignKey(enterprise_models.BillingInfo, related_name='billing_from', on_delete=models.PROTECT)
    billing_to = models.ForeignKey(enterprise_models.BillingInfo, related_name='billing_to', on_delete=models.PROTECT, blank=True,
                                   null=True)
    from_name = models.CharField(max_length=100, blank=True)
    to_name = models.CharField(max_length=100, blank=True)
    transaction = models.ForeignKey(Transaction, related_name='transaction_invoice', blank=True, null=True, on_delete=models.PROTECT)
    date_send = models.DateField(_('date send'), blank=True, null=True)

    # TODO: should this just be a textfield or is it single line only?
    description = models.TextField(_('description'), blank=True)
    view_key = models.CharField(_('view key'), max_length=36, null=True, blank=True, unique=True)
    void = models.ForeignKey(Transaction, related_name='void_invoice_transaction', blank=True, null=True, on_delete=models.PROTECT)
    date_due = models.DateField(null=True, blank=True)

    # meta-data
    date_created = models.DateTimeField(default=timezone.now)

    discussions = GenericRelation('discussions.Discussion')

    objects = managers.InvoiceQuerySet().as_manager()

    class Meta:
        app_label = 'invoices'
        unique_together = ('client', 'number')

    def __unicode__(self):
        if self.date_due:
            output = gettext("Invoice from %(billing_from)s to %(billing_to)s due %(date_due)s")
        else:
            output = gettext("Invoice from %(billing_from)s to %(billing_to)s")
        return output % {
            'billing_from': self.billing_from,
            'billing_to': self.billing_to,
            'date_due': date_format(self.date_due),
        }

    def __str__(self):
        if self.date_due:
            output = gettext("Invoice from %(billing_from)s to %(billing_to)s due %(date_due)s")
        else:
            output = gettext("Invoice from %(billing_from)s to %(billing_to)s")
        return output % {
            'billing_from': self.billing_from,
            'billing_to': self.billing_to,
            'date_due': date_format(self.date_due),
        }

    def save(self, *args, **kwargs):
        """
        Ensure blank view keys are saved as NULL.
        """
        if self.view_key == '':
            self.view_key = None

        if self.number in ('', 0, None):
            invoice = Invoice.objects.filter(client_id=self.client_id) \
                .aggregate(number=Max('number'))

            if not invoice['number']:
                invoice['number'] = 0

            self.number = invoice['number'] + 1

        return super(Invoice, self).save(*args, **kwargs)

    @property
    def is_void(self):
        return bool(self.void)

    def serialize(self):
        return {
            'id': self.pk,
            'client': self.client_id,
            'number': self.number,
            'billing_from': self.billing_from_id,
            'billing_to': self.billing_to_id,
            'from_name': self.from_name,
            'to_name': self.to_name,
            'transaction': self.transaction_id,
            'date_due': self.transaction_id and self.date_due,
            'date_send': self.date_send,
            'description': self.description,
        }

    def get_automatic_charges(self):
        """
        Returns a dictionary of charges associated with this invoice,
        keyed by line item pk.

        Executing two db queries to obtain all invoice charges is
        more efficient than one db query per invoice line item.
        """

        def pairwise_tuple(iterable):
            for a in iterable:
                yield a[0], a[1]

        def dict_from_tuple_sequence(seq):
            return dict(pairwise_tuple(seq))

        charges = {}
        expense_charge_qs = ExpenseCharge.objects.prefetch_related(
            'expense',
            'expense__account',
            'expense__transaction',
            # 'expense__transaction__payee', ** Payee has been removed from Transaction model.
            'charge',
            'charge__transaction__transaction_invoice') \
            .filter(charge__transaction__transaction_invoice=self)
        charges.update(
            dict_from_tuple_sequence(
                [(c.charge.id, c) for c in expense_charge_qs]))

        usage_charge_qs = UsageCharge.objects.select_related(
            'charge',
            'charge__transaction') \
            .filter(charge__transaction__transaction_invoice=self)
        charges.update(
            dict_from_tuple_sequence(
                [(c.charge.id, c) for c in usage_charge_qs]))

        return charges

    def copy_charges(self, profile, copy_all):
        """
        Copy all charges from this invoice into a new Invoice instance
        if `copy_all`, otherwise copy the expense and usage charges into the
        most recent draft invoice, leaving the standalone charges behind.
        """
        from aviation.apps.invoices.utils import InvoiceInfo

        if not self.void:
            return None

        invoice_info = InvoiceInfo(self)

        if copy_all:
            new_invoice = Invoice()
            new_transaction = Transaction()
        else:
            new_invoice = Invoice.objects.most_recent_draft(
                self.billing_from, self.billing_to)
            new_transaction = new_invoice.transaction

        exclude_fields = {
            'invoice': (
                'id', 'date_send', 'date_paid', 'transaction',
                'view_key', 'void', 'number', 'date_created'
            ),
            'transaction': (
                'id', 'amount', 'posted', 'date_transacted'
            ),
            'lineitem': (
                'id', 'transaction'
            )
        }

        # copy the transaction first
        for field in new_transaction._meta.fields:
            if field.name not in exclude_fields['transaction']:
                setattr(
                    new_transaction,
                    field.name,
                    getattr(self.transaction, field.name)
                )

        new_transaction.posted = False
        new_transaction.save()

        automatic_charges = self.get_automatic_charges()

        for lineitem in invoice_info.get_displayable_lineitems():
            if not copy_all and lineitem.pk not in automatic_charges:
                continue

            new_lineitem = LineItem()
            for field in lineitem._meta.fields:
                if field.name not in exclude_fields['lineitem']:
                    setattr(
                        new_lineitem,
                        field.name,
                        getattr(lineitem, field.name)
                    )

            new_lineitem.transaction = new_transaction
            new_lineitem.save()

            # Handle automatic charges for the new lineitem.
            # The 'charge' field should just be changed to the new lineitem.
            if lineitem.pk in automatic_charges:
                charge = automatic_charges[lineitem.pk]
                charge.charge = new_lineitem
                charge.save()

        # finally, copy the invoice
        for field in new_invoice._meta.fields:
            if field.name not in exclude_fields['invoice']:
                setattr(
                    new_invoice,
                    field.name,
                    getattr(self, field.name)
                )

        new_invoice.transaction = new_transaction
        new_invoice.save()
        new_invoice.recalculate_amount()

        return new_invoice

    copy_charges.alters_data = True

    def add_lineitem(self, tracked_object=None, amount=None, account=None):
        """
        Add a line item to this invoice, updating the invoice transaction
        total. Returns the new lineitem or None if it was not created.

        The `amount` parameter should be specified as a positive value
        just like user enters it on the web page.
        """
        new_lineitem = self.transaction.lineitems.create(
            tracked_object=tracked_object,
            amount=-amount,  # reverse polarity as this is a credit
            account=account,
        )
        if new_lineitem:
            initial_amount = self.transaction.amount or Decimal('0.0')
            self.transaction.amount = initial_amount + (amount or Decimal('0'))
            self.transaction.save()
            return new_lineitem
        return None

    def remove_lineitem(self, lineitem):
        """
        Remove specified lineitem from this invoice, updating the invoice
        transaction total.
        """
        if lineitem not in self.transaction.lineitems.all():
            raise ValueError(
                "Invalid lineitem (%s) for this invoice (%s)."
                % (info(lineitem), info(self.object)))

        # Rather than inverting the credit and subtracting from t.amount
        # (i.e. self.transaction.amount -= -lineitem.amount)
        # we just add the credit, yielding the same result.
        self.transaction.amount += lineitem.amount
        self.transaction.save()
        lineitem.delete()

    def recalculate_amount(self, save=True):
        """
        Recalculate the denormalized transaction amount for this invoice.

        :param save: If set to ``True`` (default) then the transaction will be
            saved if the aggregated total was altered.
        :returns: Boolean as to whether the total was altered.
        """
        old_amount = self.transaction.amount
        lineitems = info(self).get_displayable_lineitems()
        # Negate the aggregate sum since these line items are credits.
        lineitem_total = (
                list(lineitems.aggregate(models.Sum('amount')).values())[0] or
                Decimal('0'))
        self.transaction.amount = -lineitem_total
        changed = old_amount != self.transaction.amount
        if save and changed:
            self.transaction.save()
        return changed

    recalculate_amount.alters_data = True

    @property
    def status(self):
        """
        invoice status
        """
        date_transacted = self.transaction.date_transacted

        if not date_transacted:
            return _('Draft')

        if self.void:
            return _('Voided')

        unpaid = self.amount_owed() > 0

        if self.is_late():
            return _('Late')

        if unpaid:
            return _('Unpaid')
        return _('Paid')

    def is_sent(self):
        """
        True/False if the invoice has been sent or not.
        """
        if self.transaction.date_transacted:
            return True
        return False

    def is_late(self):
        return bool(self.date_due and
                    timezone.now().date() > self.date_due and
                    self.amount_owed() > 0)

    def date_sent(self):
        """
        Return date the invoice was sent.
        """
        return self.transaction.date_transacted

    @property
    def amount_collected(self):
        """
        Return amount paid towards this invoice.
        """
        # Optimization (via annotated queries) may mean the collected amount is
        # already available.

        # This optimization appears premature as the original annotation
        # sometimes is munged by Django with additional filtering in
        # the list view.
        ##        if hasattr(self, 'amount_paid'):
        ##            return self.amount_paid or 0
        d = self.collections.aggregate(models.Sum('transaction__amount'))
        return d['transaction__amount__sum'] or 0

    def amount_owed(self):
        """
        Amount owed on the invoice.
        """
        return self.transaction.amount - self.amount_collected

    def is_paid(self):
        """
        Return boolean True if invoice is paid.
        """
        return self.amount_owed() <= 0

    def can_delete(self):
        """
        Return boolean True if invoice can be deleted.
        """
        if self.transaction.date_transacted:
            return False
        else:
            return True

    def set_date_due(self):
        """
        Sets the date_due field on the invoice based on payment_terms and
        date sent (transaction.date_transacted).
        """
        days = self.PAYMENT_TERMS_DAYS.get(self.payment_terms)
        if days is not None:
            due_date = (
                    self.transaction.date_transacted +
                    datetime.timedelta(days=days))

            self.date_due = due_date
            self.save()

    set_date_due.alters_data = True

    def revoke_permissions(self, profile):
        """
        Return a list of permissions which are revoked from the ``profile`` for
        this invoice.
        """
        assert isinstance(profile, ClientProfile)

        super_obj = super(Invoice, self)
        if hasattr(super_obj, 'revoke_permissions'):
            perms = super_obj.revoke_permissions(profile)
        else:
            perms = []

        if not self.can_delete():
            perms.extend(['edit', 'delete'])
        return perms

    @property
    def discussion_type_label(self):
        return 'invoice'


class UsageCharge(models.Model):
    class Meta:
        app_label = 'invoices'

    """
    Charge for the use of an asset.
    """
    # invoice line item
    charge = models.ForeignKey(LineItem, related_name='%(class)ss', on_delete=models.CASCADE)
    # source of the charge
    source = models.ForeignKey(TrackedObject, related_name='invoice_charge', on_delete=models.CASCADE)

    def __unicode__(self):
        return '{obj.source} -> {obj.charge}' \
            .format(obj=self)

    def __str__(self):
        return '{obj.source} -> {obj.charge}' \
            .format(obj=self)


class ExpenseCharge(models.Model):
    class Meta:
        app_label = 'invoices'

    """
    Charge for an expense.
    """
    # invoice line item
    charge = models.ForeignKey(LineItem, related_name='%(class)ss', on_delete=models.CASCADE)
    # expense line item
    expense = models.ForeignKey(LineItem, related_name='invoice_charge', on_delete=models.CASCADE)

    def __unicode__(self):
        return '{obj.expense} -> {obj.charge}'.format(obj=self)

    def __str__(self):
        return '{obj.expense} -> {obj.charge}'.format(obj=self)


class Collection(models.Model):
    class Meta:
        app_label = 'invoices'

    """
    Provides the data between a collection transaction and the invoice it is
    paying off.
    """
    entered_by = models.ForeignKey(
        ClientProfile,
        related_name="%(class)s_entered_by_set",
        blank=True, null=True, on_delete=models.PROTECT
    )
    transaction = models.OneToOneField('financial.Transaction', on_delete=models.PROTECT)
    invoice = models.ForeignKey(Invoice, related_name='collections', on_delete=models.PROTECT)
    notes = models.TextField(blank=True)
    received_from = models.CharField(max_length=60, blank=True)

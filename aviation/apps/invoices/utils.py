"""
Invoicing Utils
"""
from actstream import action
import datetime
from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import MultipleObjectsReturned
from django.core.mail import get_connection
from django.core.mail import EmailMultiAlternatives
from django.urls import reverse
from django.db.models import Q
from django.db import transaction as db_transaction
from django.db import IntegrityError
from django.template.loader import render_to_string
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.utils.timezone import now

from aviation.apps.expenses import utils as expense_utils
from aviation.apps.invoices import models, forms
from aviation.apps.account.utils import get_profile_permissions
from aviation.apps.attachmentsform.models import Attachment
from aviation.apps.attachmentsform.search_filter import AttachmentsFilterMixin
from aviation.apps.core.search_filter import DateFilterMixin
from aviation.apps.core.utils import Info, info, date_format
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.financial import models as financial_models
from aviation.apps.track.models import TrackedObject
from aviation.apps.track.templatetags.row_tags import currency
from aviation.apps.utils.db import distinct_sum


def create_invoice_transaction(commit=True):
    """
    DRY utility for creating stub transaction associated with a newly
    created invoice.
    """
    transaction = financial_models.Transaction(
        transaction_type=financial_models.Transaction.INVOICE,
        posted=False
    )
    if commit:
        transaction.save()
    return transaction


def set_invoice_transaction_amount(transaction):
    """
    Denormalize the total amount of line items on the invoice model.
    Invoice lineitems are credits; total must be inverted.
    """
    # Normalize the total amount of line items on the invoice model.
    amounts = []
    for lineitem in transaction.lineitems.all():
        if lineitem.amount and isinstance(lineitem.amount, Decimal):
            amounts.append(lineitem.amount)
    amount = sum(amounts)
    # Credit invoice lineitems (invert $)
    transaction.amount = -amount
    transaction.save()


def send_invoice(invoice, request, reminder=False):
    """
    Send invoice email to recipients.
    """
    posted = invoice.transaction.post()
    if not posted:
        # transaction invalid, invoice cannot be sent.
        return False

    # Set date invoice was sent and date it is due.
    if not invoice.transaction.date_transacted:
        invoice.transaction.date_transacted = now()
        invoice.transaction.save()
    # Set the date due. Due date may be influenced
    # by when the invoice is sent.
    invoice.set_date_due()

    if not invoice.view_key:
        while True:
            try:
                with db_transaction.atomic():
                    models.Invoice.objects.filter(pk=invoice.pk)\
                        .update(view_key=str(uuid4()))
            except IntegrityError:
                # view_key exists already, try again.
                continue
            invoice = models.Invoice.objects.get(pk=invoice.pk)
            break

    subject = render_to_string('invoices/email/new_invoice_subject.txt', {
        'invoice': invoice
    })

    message = render_to_string('invoices/email/new.txt', {
        'invoice': invoice,
        'terms': _get_terms(invoice),
        'url': request.build_absolute_uri(InvoiceInfo(invoice).client_url())
    })

    from_email = 'suppoort@awarnys.com'
    recipient_list = [invoice.billing_email]
    cc_list = [invoice.billing_cc_email]
    reply_to =  [invoice.remittance_email]

    connection = get_connection(username=None,
                                password=None,
                                fail_silently=False)
    email =  EmailMultiAlternatives(subject=subject,
                        body=message,
                        from_email=from_email,
                        to=recipient_list,
                        reply_to= reply_to,
                        connection=connection,
                        cc=cc_list)
    email.extra_headers['Date']= timezone.now()
    email.send()
    return email

def _get_terms(invoice):
    terms = ''
    if invoice.payment_terms != None and invoice.payment_terms != models.Invoice.SELECT_DATE:
        terms = "({0})".format(InvoiceInfo(invoice).payment_terms())
    return terms


def void_invoice(invoice, request, data):
    """
    Convenience method to void specified invoice.
    """
    void_transaction = financial_models.Transaction.objects.create(
        date_transacted=now(),
        amount=invoice.transaction.amount * -1,
        transaction_type=invoice.transaction.transaction_type,
        posted=True
    )

    for lineitem in InvoiceInfo(invoice).get_lineitems():
        if type(lineitem.amount) == "int":
            void_transaction.lineitems.create(
                account=lineitem.account,
                amount=lineitem.amount * -1,
            )
    # set voided transaction on invoice
    invoice.void = void_transaction
    invoice.save()

    # create history record
    action.send(
        request.user_profile, verb='voided',
        action_object=invoice,
        data=dict(memo=data.get('memo')))


def copy_invoice(invoice, request, copy_all=False):
    """
    Convenience method to copy metadata
    from a previously voided invoice to a new
    invoice instance and return.
    """
    new_invoice = invoice.copy_charges(
        request.user_profile, copy_all)

    action.send(
        request.user_profile, verb='copied-charges',
        action_object=new_invoice)

    return new_invoice


def get_receivable_lineitem(transaction):
    """
    Get the related line item containing the receivable Account use to
    track the invoice.

    Returns the line item instance or ``None`` if no matching line item is
    found.
    """
    if not transaction:
        return
    receivable_lineitems = transaction.lineitems.select_related().filter(
        account__account_type=models.Account.RECEIVABLE_TYPE)
    try:
        return receivable_lineitems.get()
    except transaction.lineitems.model.DoesNotExist:
        return
    except MultipleObjectsReturned:
        # Re-raise with a more useful exception message.
        raise MultipleObjectsReturned(
            "Unexpected multiple receivable line items! %s" %
            receivable_lineitems)


def get_invoice_activity(invoice):
    """
    Get all the activity record stream associated with an invoice.
    """
    from actstream.models import action_object_stream
    activity = action_object_stream(invoice)
    return activity


def create_receivable_lineitem(invoice, billing_from):
    """
    Creates a new line item for the invoice, associated with
    ``billing_from``'s receivable account.
    """
    lineitem = invoice.transaction.lineitems.model(
        transaction=invoice.transaction)
    # obtain receivable account for BillingFrom object (should be a Company)
    company = billing_from.billing_object
    assert isinstance(company, enterprise_models.Company)
    receivables = company.accounts.filter(
        account_type=financial_models.Account.RECEIVABLE_TYPE)
    lineitem.account = receivables[0] if len(receivables) > 0 else None
    lineitem.amount = invoice.transaction.amount
    lineitem.save()
    return lineitem


def create_collection(invoice, profile, data):
    """
    Creates a Collection associated with an existing invoice.

    Data can be form.cleaned_data or request.POST data.

    `data` must be valid for use in this function. I.e. we expect
    form validation or API serializer validation of data prior
    to use here.

    See CollectionForm or InvoiceCollectionSerializer for expected
    and required fields.
    """
    # authorize permissions, assure object can be accessed
    try:
        # determine the receivable account used for the invoice
        receivable_lineitem = invoice.transaction.lineitems.get(
            account__account_type=financial_models.Account.RECEIVABLE_TYPE)
    except financial_models.LineItem.DoesNotExist:
        error = {'error':
                 'Line item associated with receivable account not found.'}
        return error
    receivable_account = receivable_lineitem.account

    # create new COLLECTION transaction
    transaction = financial_models.Transaction.objects.create(
        amount=data.get('amount'),
        date_transacted=data.get('date_paid'),
        transaction_type=financial_models.Transaction.COLLECTION,
    )

    # add line item: credit the receivable account
    transaction.lineitems.create(
        account=receivable_account,
        amount=-Decimal(data.get('amount'))  # note the inversion
    )

    # add line item: debit the income account
    deposit_to_account = data.get('deposit_to')

    # API passes `pk`, not an Account instance.
    if isinstance(deposit_to_account, int):
        try:
            deposit_to_account = (financial_models.Account.objects
                                  .get(pk=deposit_to_account))
        except financial_models.Account.DoesNotExist:
            error = {'deposit_to': 'Account to deposit to does not exist.'}
            return error

    transaction.lineitems.create(
        account=deposit_to_account,
        amount=Decimal(data.get('amount'))
    )

    # associate the new transaction with the invoice via Collection
    models.Collection.objects.create(
        entered_by=profile,
        invoice=invoice,
        transaction=transaction,
        received_from=data.get('received_from'),
        notes=data.get('comment'),
    )

    action.send(
        profile, verb='invoice-collection',
        action_object=invoice)
    return {"status": "success",
            "message": "Invoice collection recorded successfully."}


class InvoiceInfo(Info):
    """
    InvoicingInfo class.
    """

    url_key = 'invoice-%s'

    @staticmethod
    def match(obj):
        return isinstance(obj, models.Invoice)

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

    def construct_url(self, name):
        """
        Helper method that can handle the generic construction of common
        formatted urls.
        """
        return reverse(self.construct_url_key(name), args=[self.obj.number])

    def add_url(self):
        return self.construct_url('add')

    def detail_url(self):
        return self.construct_url('detail')

    def edit_url(self):
        return self.construct_url('edit')

    def delete_url(self):
        return self.construct_url('delete')

    def send_url(self):
        return self.construct_url('send')

    def void_url(self):
        return self.construct_url('void')

    def collection_url(self):
        return self.construct_url('collection')

    def client_url(self):
        return reverse('invoice-client', kwargs={
            'number': self.obj.number,
            'view_key': self.obj.view_key
        })

    def amount(self):
        return self.obj.transaction.amount

    def paid(self):
        """
        Amount paid on the invoice.
        """
        return self.obj.amount_collected

    def amount_owed(self):
        """
        Amount left owed on the invoice.
        """
        return self.obj.amount_owed()

    def has_send_errors(self):
        """
        Returns a list of form errors preventing sending of `obj`.
        """
        data = forms.forms.model_to_dict(self.obj)
        form = forms.CanSendInvoiceForm(
            client=self.obj.client,
            data=data,
            instance=self.obj
        )
        return form.errors

    def can_send_invoice(self):
        """
        Check if the invoice has any errors that should prevent sending.
        """
        send_errors = self.has_send_errors()

        if send_errors:
            return False, send_errors

        # a valid invoice has at least one lineitem.
        displayable_lineitems = self.get_displayable_lineitems(
            with_errors=True)
        if not displayable_lineitems:
            return False, {"lineitems": "At least one lineitem is required."}

        lineitem_errors = [item.errors for item in displayable_lineitems]
        if any(lineitem_errors):
            return False, lineitem_errors

        return True, None

    def payment_terms(self):
        if self.obj.payment_terms is None:
            return _("None")
        elif (self.obj.payment_terms == models.Invoice.SELECT_DATE and
                self.obj.date_due):
            return date_format(self.obj.date_due)
        else:
            return self.obj.get_payment_terms_display()

    def get_lineitems(self):
        from aviation.apps.expenses.views import LINEITEM_ORDERING
        return self.obj.transaction.lineitems\
               .select_related('tracked_object', 'account', 'transaction')\
               .order_by(*LINEITEM_ORDERING)

    def get_displayable_lineitems(self, with_errors=False):
        # 9-10-2022 added .filter(amount__lte=0) so that negative amount lineitems don't show up on the invoice detail
        # This is counter intuitive, however, lineitems use a ledger system where positive and negative lineitems are
        # created that balance out to 0
        if not hasattr(self, '_lineitems'):
            lineitems = self.get_lineitems().filter(
                Q(account__isnull=True) |
                ~Q(account__account_type=
                   financial_models.Account.RECEIVABLE_TYPE))\
                .filter(amount__lte=0)
            self._lineitems = lineitems
        if with_errors:
            for lineitem in self._lineitems:
                form_data = forms.forms.model_to_dict(lineitem)
                lineitem.errors = forms.SendLineItem(data=form_data).errors

        return self._lineitems

    def get_auto_created_lineitems(self):
        """
        Returns a queryset of displayable auto-created line items
        (i.e. those linked to expense charges).
        """
        return self.get_displayable_lineitems().filter(
            ~Q(expensecharges=None) | ~Q(usagecharges=None)
        )

    def is_sent(self):
        return bool(self.obj.transaction.date_transacted)


class BaseChargeInfo(Info):
    """
    Abstract class used by XXXChargeInfo classes.
    """

    class Meta:
        abstract = True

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

    def serialize(self):
        return {
            'title': self.title(),
            'subtitle': self.subtitle(),
            'source_url': self.source_url(),
        }


class ExpenseChargeInfo(BaseChargeInfo):
    """
    Expense related charge information.
    """

    @staticmethod
    def match(obj):
        return isinstance(obj, models.ExpenseCharge)

    def title(self):
        return self.obj.expense.transaction.transaction_expense.get().payee

    def subtitle(self):
        date = self.obj.expense.date or \
            self.obj.expense.transaction.date_transacted

        return _('Expensed on {date} ({account})').format(
            date=date,
            account=self.obj.expense.account)

    def source_url(self):
        """
        expense associated with this charge
        """
        return info(self.obj.expense.transaction
                    .transaction_expense.get()).detail_url()

    @property
    def source(self):
        return self.obj.expense

    @property
    def charge_type(self):
        """
        used by the front end
        """
        return 'E'


class UsageChargeInfo(BaseChargeInfo):
    """
    Charge information related to use of a TrackedObject.
    """

    @staticmethod
    def match(obj):
        return isinstance(obj, models.UsageCharge)

    def title(self):
        rate = self.obj.source.rate or \
            Decimal('0')
        return '{asset} @ ${rate}/hr'.format(
            asset=str(info(self.obj.source.asset_used)),
            rate=currency(rate))

    def subtitle(self):
        return ''

    def source_url(self):
        return info(self.obj.source).detail_url()

    @property
    def source(self):
        return self.obj.source

    @property
    def charge_type(self):
        """
        used by the front end
        """
        return 'U'


def update_expense_charges(expense, profile, legacy_client):
    """
    This method deals with an expense/bill when it is posted
    and posted expenses/bills which are edited and saved.

    For each line item with an invoicee but not associated by an ExpenseCharge
    to an invoice line item, create a new invoice line item attached to the
    most recent draft invoice between Expense :: Paid by account ::
    Company :: BillingInfo and expense line item invoicee.

    The invoice line item income account should be None. The invoice line item
    tracked_object should be the same as the expense line item tracked_object.
    The invoice line item amount should be the same as the expense line item
    amount.

    Finally, create an ExpenseCharge connecting the two line items.
    """

    # Bail from here if the client does not have invoicing.
    if not expense.client.subscription.level.has_invoicing:
        return

    # Do not allow ExpenseCharges to be created if the transaction
    # created date is older than May 9th, 2013 (ESS migration date)
    # and transaction was created by ``legacy_client``.
    ess_date = datetime.datetime(2013, 5, 9)
    naive_ess_date = timezone.make_aware(ess_date, timezone=timezone.get_current_timezone())
    if (expense.date_created <= naive_ess_date and
            legacy_client and
            expense.created_by.client.pk == legacy_client.pk):
        return

    expense_info = expense_utils.ExpenseInfo(expense)
    payable_lineitem = expense_info.get_payment_lineitem()

    if not payable_lineitem:
        # Must have this to determine who is sending invoice.
        return

    billing_from = enterprise_models.BillingInfo.objects.get_for_object(
        payable_lineitem.account.company)

    recalculate_invoices = set()

    attachments = list(expense.attachments.all())

    for expense_lineitem in expense_info.get_displayable_lineitems():
        if (not expense_lineitem.invoicee or
                expense_lineitem.invoicee == billing_from):
            continue

        try:
            expense_charge = models.ExpenseCharge.objects\
                .get(expense=expense_lineitem)
            invoice_lineitem = expense_charge.charge
            invoice = None
        except models.ExpenseCharge.DoesNotExist:
            invoice = models.Invoice.objects.most_recent_draft(
                billing_from, expense_lineitem.invoicee)
            invoice_lineitem = invoice.add_lineitem(
                amount=expense_lineitem.amount)
            expense_charge = models.ExpenseCharge.objects.create(
                expense=expense_lineitem, charge=invoice_lineitem)

            # add Transaction attachments to the lineitem
            for attachment in attachments:
                Attachment(
                    attached_to=invoice_lineitem,
                    uploaded_by=attachment.uploaded_by,
                    attachment_file=attachment.attachment_file,
                    date_uploaded=attachment.date_uploaded
                ).save()

        if invoice_lineitem.amount != -expense_lineitem.amount:
            if not invoice:
                # Swap polarity since expense line item is a debit and
                # invoice line item is a credit.
                invoice_lineitem.amount = -expense_lineitem.amount
                invoice_lineitem.save()
                invoice = (invoice_lineitem.transaction.transaction_invoice
                           .get())
            recalculate_invoices.add(invoice)

        fields = ('tracked_object_id', 'charge_units')
        for field in fields:
            setattr(invoice_lineitem, field, getattr(expense_lineitem, field))
        expense_info = ExpenseChargeInfo(expense_charge)
        invoice_lineitem.description = '{title} {subtitle}'.format(
            title=expense_info.title(),
            subtitle=expense_info.subtitle())
        invoice_lineitem.save()

    for invoice in recalculate_invoices:
        invoice.recalculate_amount()


def update_usage_charges(trip, profile, legacy_client):
    """
    This method deals with trip legs which are edited.

    For each leg with an invoicee but not associated by an UsageCharge
    to an invoice line item, create a new invoice line item attached to the
    most recent draft invoice between Leg :: Asset Used :: Owner ::
    BillingInfo and Leg :: Invoicee.

    The invoice line item income account should be None.
    The invoice line item tracked_object should be the leg in question.
    The invoice line item amount should be Leg :: Engine Hours multiplied by
    Leg :: Asset Used :: Rate.

    Finally, create an UsageCharge connecting the invoice line item and leg.
    """

    # Bail from here if the client does not have invoicing.
    if not profile.client.subscription.level.has_invoicing:
        return

    from aviation.apps.trip import utils as trip_utils

    # Do not allow UsageCharges to be created if the trip
    # added date is older than May 9th, 2013 (ESS migration date)
    # and trip was created by ``legacy_client``.
    ess_date = datetime.date(2013, 5, 9)
    if (trip.date_added <= ess_date and
            legacy_client and
            trip.created_by.client.pk == legacy_client.pk):
        return

    trip_info = trip_utils.TripInfo(trip)
    attachments = list(trip.attachments.all())
    recalculate_invoices = set()

    for leg in trip_info.legs:
        if not leg.asset_used or not leg.engine_hours or not leg.invoicee:
            continue

        billing_from = enterprise_models.BillingInfo.objects.get_for_object(
            leg.asset_used.owner)

        # No need to create a charge if invoicer and invoicee
        # are the same entity.
        if billing_from == leg.invoicee:
            continue

        charge_amount = leg.rate and \
            leg.rate * leg.engine_hours or 0

        try:
            usage_charge = models.UsageCharge.objects.get(source=leg)
            invoice_lineitem = usage_charge.charge
            charge_exists = True
        except models.UsageCharge.DoesNotExist:
            invoice = models.Invoice.objects.most_recent_draft(
                billing_from, leg.invoicee)
            invoice_lineitem = invoice.add_lineitem(amount=charge_amount)
            usage_charge = models.UsageCharge.objects.create(
                source=leg, charge=invoice_lineitem)
            charge_exists = False

            # add trip attachments to the invoice lineitem
            for attachment in attachments:
                Attachment(
                    attached_to=invoice_lineitem,
                    uploaded_by=attachment.uploaded_by,
                    attachment_file=attachment.attachment_file,
                    date_uploaded=attachment.date_uploaded
                ).save()

        if invoice_lineitem.amount != -charge_amount:
            if charge_exists:
                # Swap polarity since invoice line item is a credit.
                invoice_lineitem.amount = -charge_amount
                invoice_lineitem.save()
                invoice = (invoice_lineitem.transaction.transaction_invoice
                           .get())
            recalculate_invoices.add(invoice)

        invoice_lineitem.tracked_object = leg
        invoice_lineitem.charge_units = leg.engine_hours
        invoice_lineitem.charge_rate = leg.rate
        invoice_lineitem.description = UsageChargeInfo(usage_charge).title()
        invoice_lineitem.save()

    for invoice in recalculate_invoices:
        invoice.recalculate_amount()


def aircraft_owner_changed(aircraft):
    """
    The owner of `aircraft` has changed, move unsent UsageCharges
    for that aircraft to the correct invoice.
    """

    # Bail from here if the client does not have invoicing.
    if not aircraft.owner.client.subscription.level.has_invoicing:
        return

    unsent_aircraft_charges = (models.UsageCharge.objects
        .select_related('source__category', 'charge__transaction')
        .prefetch_related('charge__transaction__transaction_invoice')
        .filter(
            source__asset_used=aircraft,
            charge__transaction__date_transacted__isnull=True
        )
    )

    billing_from = enterprise_models.BillingInfo.objects \
        .get_for_object(aircraft.owner)

    # Move usage charges to most recent invoice between
    # new aircraft owner and leg invoicee.
    for usage_charge in unsent_aircraft_charges:

        leg = usage_charge.source
        lineitem = usage_charge.charge
        orig_invoice = usage_charge.charge.transaction \
            .transaction_invoice.get()

        # Remove the charge and the line item from original invoice if
        # invoicee and new owner are the same
        if leg.invoicee == billing_from:
            usage_charge.delete()
            orig_invoice.remove_lineitem(lineitem)
            continue

        move_to_invoice = models.Invoice.objects.most_recent_draft(
            billing_from,
            usage_charge.source.invoicee
        )

        # Associate the line item with the move to invoice instead
        # of the original invoice
        lineitem.transaction = move_to_invoice.transaction
        lineitem.save()

        # Update both invoice's amounts
        orig_invoice.recalculate_amount()
        move_to_invoice.recalculate_amount()


def get_charges_total(queryset):
    total = distinct_sum(queryset, field_name='amount')

    return -total


def lineitems_for_client(queryset, client):
    """
    Returns `queryset` filtered for LineItems associated with ``client``.
    """
    queryset = queryset.filter(
        transaction__transaction_invoice__client=client)
    return queryset


def lineitems_for_profile(queryset, profile):
    """
    Returns `queryset` filtered for LineItems ``profile`` can view.
    """
    queryset = lineitems_for_client(queryset, profile.client)
    has_perm = get_profile_permissions(profile, "view")
    if not has_perm:
        return lineitems_associated_only(queryset, profile)
    return queryset


def lineitems_associated_only(queryset, profile, alternative_filter=None):
    """
    Returns `queryset` filtered for LineItems associated with ``profile``.

    :param alternative_filter: Pass a Q object to broaden the standard
        profile check filters.
    """
    alternative_filter = alternative_filter or Q()
    return queryset.filter(
        alternative_filter |
        Q(transaction__transaction_invoice__collaborate_owner=profile) |
        Q(transaction__transaction_invoice__collaborators=profile)
    ).distinct()


class ChargeFilterMixin(DateFilterMixin, AttachmentsFilterMixin):
    """
    Base mixin class for filtering charges.
    """

    def empty_date_first(self, queryset, field_name='date'):
        return queryset.extra(
            select={'nodate': '{0}.{1} is null'.format(
                queryset.model._meta.db_table, field_name)})

    def filter_invoice_lineitems(self, queryset, profile):
        """
        Return lineitems from the queryset which are part of
        invoice transactions.
        """
        assert(queryset.model == financial_models.LineItem)
        # Restrict to just invoices.
        queryset = (queryset.filter(transaction__transaction_type=
                                    models.Transaction.INVOICE)
                    )
        # Restrict to just line items ``profile`` can view.
        queryset = lineitems_for_profile(queryset, profile)
        return queryset

    def filter_invoice_queryset(self, queryset, filter_params):
        """
        Apply a series of filters to an invoice lineitem queryset.
        `filter_params` should be a dictionary of search terms and values.
        """

        # The `trip` parameter is not a filter form field,
        # it is a GET querystring. Therefore it's value is not
        # a TrackedObject but rather the PK for a TrackedObject.
        if filter_params.get('trip'):
            trip = TrackedObject.objects.get(pk=filter_params.get('trip'))
            tracked_ids = [to.pk for to in trip.descendants(include_self=True)]
            queryset = queryset.filter(
                tracked_object__pk__in=tracked_ids
            )

        return queryset

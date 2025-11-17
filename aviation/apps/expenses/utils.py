"""
Utility functions for the expenses app.

"""

from decimal import Decimal

import datetime

from django import forms as django_forms
from django.core.exceptions import MultipleObjectsReturned
from django.urls import reverse
from django.db.models import F, Q, Sum
from django.http import HttpRequest
from django.template.loader import render_to_string

from . import models

from aviation.apps.core.models import SystemComment
from aviation.apps.account.utils import get_profile_permissions
from aviation.apps.attachmentsform.search_filter import AttachmentsFilterMixin
from aviation.apps.core.search_filter import DateFilterMixin
from aviation.apps.core.utils import Info, date_format
from aviation.apps.discussions import utils as discussion_utils
from aviation.apps.discussions.models import Discussion
from aviation.apps.financial import models as financial_models
from aviation.apps.notifications import models as notification_models
from aviation.apps.track.models import TrackedObject
from aviation.apps.track.templatetags.row_tags import currency
from aviation.apps.utils.db import distinct_sum

import logging

logger = logging.getLogger(__name__)

PAYMENT_TYPES = [financial_models.Account.BANK_TYPE,
                 financial_models.Account.CREDIT_CARD_TYPE,
                 financial_models.Account.PAYABLE_TYPE]

def filter_unpaid(queryset):
    """
    Filter a queryset of expenses to only show those unpaid.
    """
    queryset = queryset.filter(transaction__transaction_type=
                               financial_models.Transaction.BILL_TYPE)
    # Exclude bills that have been completely paid off.
    queryset = (queryset
                .annotate(paid=Sum('payments__transaction__amount'))
                .filter(Q(paid__lt=F('transaction__amount')) | Q(paid=None))
                )
    return queryset


def filter_paid(queryset):
    """
    Filter a queryset of expenses to only show those paid.
    """
    # Filter to expenses and bills that have been completely paid off.
    queryset = (queryset
                .annotate(paid=Sum('payments__transaction__amount'))
                .filter(Q(paid__gte=F('transaction__amount')) |
                        Q(transaction__transaction_type=
                          financial_models.Transaction.EXPENSE_TYPE)))
    return queryset


def get_expenses_total(queryset):
    total = distinct_sum(queryset, field_name='amount')
    return total


def get_payment_lineitem(expense):
    """
    Get the line item containing the Account used to pay for the
    expense (or bill).

    Returns the line item instance or ``None`` if no matching line item is
    found.
    """
    if not expense or not expense.transaction:
        return
    # Some optimizing methods may attach the payment line item to the
    # expense early.
    if hasattr(expense, 'payment_lineitem'):
        return expense.payment_lineitem

    if expense.transaction.is_posted:
        payments = expense.payments.all()  # may be None
    else:
        payments = None

    if payments:
        # `Payment` instances are only associated with paid bills
        # and use either bank or credit card.
        payment_lineitems = (payments[0].transaction.lineitems
                             .select_related().filter(
                                 account__account_type__in=
                                 [financial_models.Account.BANK_TYPE,
                                  financial_models.Account.CREDIT_CARD_TYPE]))
    else:
        # Payment line item account for unposted expense or
        # unpaid bill is one of PAYMENT_TYPES.
        payment_lineitems = (expense.transaction.lineitems.select_related()
                             .filter(account__account_type__in=PAYMENT_TYPES))
    try:
        return payment_lineitems.get()
    except financial_models.LineItem.DoesNotExist:
        return
    except MultipleObjectsReturned:
        # Re-raise with a more useful exception message.
        raise MultipleObjectsReturned(
            "Unexpected multiple payment line items! %s" % payment_lineitems)


def update_payment_lineitem(expense, data, commit=True):
    """
    Updates an existing line item or creates a new one.
   `data` is a dictionary, often provided from a form's `cleaned_data`.

    Required keys:
      `paid`: True or False
      `account`: required if paid==True
         or
      `account_unpaid`: required if paid==False

    Optional key:
      `amount`: amount of the payment

    Returns payment line item if successful, None otherwise.
    """
    # Check for required information
    if not 'paid' in data:
        return
    if data['paid']:
        if not 'account' in data:
            return
    else:
        if not 'account_unpaid' in data:
            return

    lineitem = get_payment_lineitem(expense)
    if not lineitem:
        lineitem = financial_models.LineItem(transaction=expense.transaction)

    account = data.get('account' if data['paid'] else 'account_unpaid')
    if isinstance(account, financial_models.Account):
        lineitem.account = account
    else:
        try:
            account = financial_models.Account.objects.get(pk=account)
            lineitem.account = account
        except financial_models.Account.DoesNotExist:
            pass

    if not lineitem.account:
        # No account specified? Remove existing payment line item.
        if lineitem.pk:
            lineitem.delete()
        return

    if 'amount' in data:
        amount = data['amount']
        if amount and not isinstance(amount, Decimal):
            amount = Decimal(amount)
        lineitem.amount = amount and amount * -1 or None

    if commit:
        lineitem.save()

    return lineitem


def balanced_for_submission(expense):
    """
    Check if ``expense`` is balanced for submission.

    Return False if line item aggregate is non-zero and a payment
    line item exists, or if transaction amount != aggregate and
    no payment line item exists.
    Return True if everything looks good.
    """
    balanced = True
    aggregate = expense.transaction.lineitems_aggregate()
    if aggregate:
        expense_info = ExpenseInfo(expense)
        payment_lineitem = expense_info.get_payment_lineitem()
        if not payment_lineitem:
            # Can submit without payment line item if
            # transaction amount == line item total.
            balanced = (expense.transaction.amount == aggregate)
        else:
            balanced = False

    return balanced


def lineitems_unpaid(queryset):
    """
    Filter a queryset of lineitems to only show those unpaid.
    """
    # Unpaid transactions are always bills.
    queryset = queryset.filter(
        transaction__transaction_type=financial_models.Transaction.BILL_TYPE)

    # Get expenses associated with these line items.
    expense_queryset = (models.Expense.objects
                        .filter(transaction__pk__in=
                                queryset.values('transaction')))

    # Exclude bills that have been completely paid off.
    queryset = queryset.filter(
        transaction__transaction_expense__in=filter_unpaid(expense_queryset))
    return queryset


def lineitems_paid(queryset):
    """
    Returns `queryset` filtered for paid LineItems.
    """
    # Get expenses associated with these line items.
    expense_queryset = (models.Expense.objects
                        .filter(transaction__pk__in=
                                queryset.values('transaction')))

    # Filter to expenses and bills that have been completely paid off.
    queryset = queryset.filter(
        transaction__transaction_expense__in=filter_paid(expense_queryset))
    return queryset


def lineitems_draft(queryset):
    """Returns `queryset` filtered for unsubmitted LineItems."""
    queryset = queryset.filter(
        transaction__transaction_expense__date_submitted=None)
    return queryset


def lineitems_submitted(queryset):
    """Returns `queryset` filtered for submitted LineItems."""
    queryset = queryset.exclude(
        transaction__transaction_expense__date_submitted=None)
    return queryset


def lineitems_for_client(queryset, client, include_drafts=False):
    """
    Returns `queryset` filtered for LineItems associated with ``client``.
    """
    queryset = queryset.filter(
        transaction__transaction_expense__client=client)
    if not include_drafts:
        queryset = lineitems_exclude_drafts(queryset)
    return queryset


def lineitems_for_profile(queryset, profile):
    """
    Returns `queryset` filtered for LineItems ``profile`` can view.
    """
    queryset = lineitems_for_client(queryset,
                                    profile.client,
                                    include_drafts=True)
    has_perm = get_profile_permissions(profile, "view")
    if not has_perm:
        return lineitems_associated_only(queryset, profile)
    return lineitems_exclude_drafts(queryset, except_profile=profile)


def lineitems_associated_only(queryset, profile, alternative_filter=None):
    """
    Returns `queryset` filtered for LineItems associated with ``profile``.

    :param alternative_filter: Pass a Q object to broaden the standard
        profile check filters.
    """
    alternative_filter = alternative_filter or Q()
    return queryset.filter(
        alternative_filter |
        Q(transaction__transaction_expense__created_by=profile) |
        Q(transaction__transaction_expense__collaborate_owner=profile) |
        Q(transaction__transaction_expense__collaborators=profile)
    ).distinct()


def lineitems_exclude_drafts(queryset, except_profile=None):
    """
    Returns `queryset` filtered for LineItems which are not drafts.

    :param except_profile: Include drafts associated with this
        client profile.
    """
    filter_ = ~Q(transaction__transaction_expense__date_submitted=None)
    if except_profile:
        return lineitems_associated_only(queryset, except_profile, filter_)
    return queryset.filter(filter_)


def get_paid_and_unpaid_lineitems(queryset):
    """
    Return `queryset` of LineItems which are both paid and unpaid
    expenses and bills
    """
    return (queryset
            .filter(transaction__transaction_type__in=[
                financial_models.Transaction.EXPENSE_TYPE,
                financial_models.Transaction.BILL_TYPE]))


def exclude_payment_account_line_items(queryset):
    """
    Return `queryset` of LineItems that doesn't include payment account line
    items.
    """
    return (queryset
            .filter(~Q(account__account_type__in=PAYMENT_TYPES) |
                    Q(account__isnull=True))
            )


def expense_form_errors(expense, form_class, profile):
    """
    Return errors from instantiated expense form.
    """
    data = django_forms.model_to_dict(expense)
    data.update(paid=not expense.is_bill)

    form = form_class(
        request=HttpRequest(),  # used by the attachments form
        profile=profile,
        data=data,
        instance=expense
    )
    payment_lineitem = get_payment_lineitem(expense)
    if payment_lineitem:
        if expense.is_bill:
            form.data['account_unpaid'] = payment_lineitem.account_id
        else:
            form.data['account'] = payment_lineitem.account_id

        """
        This looks a bit weird, like maybe there's no form validation
        happening. Ah, it tripped up Greg and Graham pretty badly too,
        so don't feel bad. '.errors' is a class property which runs
        `full_clean` on the form when referenced!

        If you were initially looking at this and scratching your head,
        I hope you learned something. I sure did!
        """
    return form.errors


def check_post_requirements(expense, lineitems, profile):
    from . import forms

    # validate via ExpensePostedForm
    post_errors = expense_form_errors(expense, forms.ExpensePostedForm, profile)

    if not post_errors:
        postable = True
    else:
        postable = False

    # submittable expenses have at least one lineitem.
    if not lineitems:
        postable = False
    else:
        for lineitem in lineitems:
            # check for missing requirements on LineItem
            form_data = forms.forms.model_to_dict(lineitem)
            form = forms.LineItemSubmitForm(data=form_data)
            #
            # nothing done with these errors now, but
            # we may want to display them later?
            #
            lineitem.errors = form.errors

        if any([item.errors for item in lineitems]):
            postable = False

    return postable, post_errors


def check_submit_requirements(expense, lineitems, profile):
    """
    Checks if `expense` meets requirements for submission.
    Checks `lineitems` for submission validity.
    Returns tuple: submittable (boolean), submit errors (list).
    """
    from . import forms

    submittable = True
    submit_errors = []

    if expense.is_submitted:
        submittable = False
    else:
        # check for missing requirements on Expense
        errors = expense_form_errors(expense, forms.ExpenseSubmitForm, profile)
        if errors:
            submittable = False
            submit_errors = errors

        # submittable expenses have at least one lineitem.
        if not lineitems:
            submittable = False
        else:
            for lineitem in lineitems:
                # check for missing requirements on LineItem
                form_data = forms.forms.model_to_dict(lineitem)
                form = forms.LineItemSubmitForm(data=form_data)
                #
                # nothing done with these errors now, but
                # we may want to display them later?
                #
                lineitem.errors = form.errors

            if any([item.errors for item in lineitems]):
                submittable = False

        if submittable:
            balanced = balanced_for_submission(expense)
            if not balanced:
                submittable = False

    return submittable, submit_errors


def submit_notify_reviewers(expense, profile, reviewers):
    """
    Send directed comments required for submitted/completed expenses/bills.
    """
    if reviewers:
        if not profile.is_admin():
            discussion_utils.system_directed_discussion(
                expense,
                SystemComment.TRANSACTION_PENDING_REVIEW,
                profile,
                recipients=reviewers,
            )

            # Notify the default reviewer about a new expense to review.
            message = render_to_string(
                'expenses/notifications/pending_review.html',
                {'profile': profile,
                 'object': expense,
                 }
            )
            notification_models.Message.objects.create(
                profile=reviewers[0],
                text=message.strip()
            )


def post_notify_executive_reviewers(expense, profile, reviewers):
    """
    Send directed comments required for posted expenses/bills.
    """
    logger.info('post_notify_executive_reviewers')
    if reviewers:
        logger.info('have reviewers')
        discussion_utils.remove_and_create_system_directed_discussion(
            expense,
            SystemComment.EXECUTIVE_REVIEW_REQUESTED,
            profile,
            recipients=reviewers,
        )


def clear_reviewer_notifications(expense, profile):
    """
    Find uncleared COMPANY_PAYING_MISSING and BILL_PAYMENT_DUE
    notifications and clear all of them from this expense.
    """
    discussions = expense.discussions.filter(
        system_comment__in=[SystemComment.COMPANY_PAYING_MISSING[0],
                            SystemComment.BILL_PAYMENT_DUE[0],
                            ],
        mentions__date_cleared=None,
    )
    for discussion in discussions:
        discussion_utils.clear_all_mentions(discussion, profile)


def clear_transaction_pending_notifications(expense, profile):
    """
    Find uncleared TRANSACTION_PENDING_REVIEW notifications
    and clear all fo them for this expense.
    """
    system_comment_index = SystemComment.TRANSACTION_PENDING_REVIEW[0]
    discussions = expense.discussions.filter(
        system_comment=system_comment_index,
        mentions__date_cleared=None,
    )
    for discussion in discussions:
            discussion_utils.clear_all_mentions(discussion, profile)


def overhead_choices(client):
    all_overhead = (TrackedObject.objects
                    .for_client(client)
                    .active()
                    .filter(category__slug='overhead')
                    .order_by('title')
                    .select_related('category')
                    )

    overhead_choices = []
    for overhead in all_overhead:
        title = str(overhead.title)
        overhead_choices.append((overhead.pk, title))

    return overhead_choices, all_overhead

class ExpenseFilterMixin(DateFilterMixin, AttachmentsFilterMixin):

    """
    Base mixin class for expense search and filter views.
    """

    def empty_date_first(self, queryset, field_name='date'):
        return queryset.extra(
            select={'nodate': '{0}.{1} is null'.format(
                queryset.model._meta.db_table, field_name)})

    def filter_expense_lineitems(self, queryset, profile):
        """
        Return lineitems from the queryset which are part of
        expenses or bills but not other types of transactions.
        """
        assert(queryset.model == financial_models.LineItem)
        # Restrict to just paid and unpaid expenses.
        queryset = get_paid_and_unpaid_lineitems(queryset)
        # Don't include payment-account-related line items.
        # Do include line items without any assigned account.
        queryset = exclude_payment_account_line_items(queryset)

        # make sure we don't show memorized expense line items
        queryset = queryset.filter(transaction__transaction_expense__memorized=False)

        # Restrict to just line items ``profile`` can view.
        queryset = lineitems_for_profile(queryset, profile)
        return queryset

    def filter_expense_queryset(self, queryset, filter_params):
        """
        Apply a series of filters to an expense lineitem queryset.
        `filter_params` should be a dictionary of search terms and values.
        """
        missing_Q = Q()
        is_missing = filter_params.get('missing', [])

        if filter_params.get('expensed_by'):
            queryset = queryset.filter(
                transaction__transaction_expense__expensed_by__in=
                filter_params.get('expensed_by'))

        if filter_params.get('passenger'):
            passenger_list = filter_params.get('passenger')
            queryset = queryset.filter(
                Q(tracked_object__passengers__in=passenger_list) |
                Q(tracked_object__children__passengers__in=passenger_list))\
                .distinct()

        # Combine these two Q objects
        transaction_date_q = self.filter_dates_q(
            filter_params.get('expense_date_range_start'),
            filter_params.get('expense_date_range_end'),
            'transaction__date_transacted')
        lineitem_date_q = self.filter_dates_q(
            filter_params.get('expense_date_range_start'),
            filter_params.get('expense_date_range_end'),
            'date')
        queryset = queryset.filter(transaction_date_q | lineitem_date_q)

        queryset = self.filter_dates(
            queryset,
            start=filter_params.get('submit_date_range_start'),
            end=filter_params.get('submit_date_range_end'),
            field_name='transaction__transaction_expense__date_submitted')

        queryset = self.filter_dates(
            queryset,
            start=filter_params.get('trip_date_range_start'),
            end=filter_params.get('trip_date_range_end'),
            field_name='tracked_object__start_date',
            end_field_name='tracked_object__end_date')

        fieldname = 'payee'
        if filter_params.get(fieldname):
            payee = filter_params.get(fieldname)
            queryset = queryset.filter(
                transaction__transaction_expense__payee__iexact=payee)
        elif fieldname in is_missing:
            missing_Q |= Q(transaction__transaction_expense__payee='')

        fieldname = 'check_number'
        if filter_params.get(fieldname):
            check_number = filter_params.get(fieldname)
            queryset = queryset.filter(
                transaction__transaction_expense__check_number__iexact=
                check_number)

        # Cannot use "if data.get('amount'):" conditional because `amount`
        # could be Decimal('0.0') which evaluates as False yet is a valid
        # amount search term.
        fieldname = 'amount'
        if filter_params.get(fieldname) is not None:
            amount = filter_params.get(fieldname)
            queryset = queryset.filter(
                Q(amount=amount) |
                Q(transaction__amount=amount))
        elif fieldname in is_missing:
            missing_Q |= Q(amount=None)
            missing_Q |= Q(transaction__amount=None)

        fieldname = 'location'
        location = filter_params.get(fieldname)
        if location:
            queryset = queryset.filter(location=location)
        elif fieldname in is_missing:
            missing_Q |= Q(location=None)

        fieldname = 'description'
        description = filter_params.get(fieldname)
        if description:
            queryset = queryset.filter(description__icontains=description)
        elif fieldname in is_missing:
            missing_Q |= Q(description='')

        if filter_params.get('payment_status') == 'paid':
            queryset = lineitems_paid(queryset)
        elif filter_params.get('payment_status') == 'unpaid':
            queryset = lineitems_unpaid(queryset)

        if filter_params.get('aircraft'):
            queryset = queryset.filter(
                tracked_object__in=filter_params.get('aircraft'))

        if filter_params.get('overhead'):
            queryset = queryset.filter(
                tracked_object__in=filter_params.get('overhead'))

        # The `trip` parameter is not a filter form field,
        # it is a GET querystring. Therefore it's value is not
        # a TrackedObject but rather the PK for a TrackedObject.
        if filter_params.get('trip'):
            trip = TrackedObject.objects.get(pk=filter_params.get('trip'))
            tracked_ids = [to.pk for to in trip.descendants(include_self=True)]
            queryset = queryset.filter(
                tracked_object__pk__in=tracked_ids
            )

        fieldname = 'category'
        category = filter_params.get(fieldname)
        if category:
            categories = [cat for cat in
                          category.descendants(include_self=True)]
            queryset = queryset.filter(account__in=categories)
        elif fieldname in is_missing:
            missing_Q |= Q(account=None)

        fieldname = 'invoicee'
        invoicee = filter_params.get(fieldname)
        if invoicee:
            queryset = queryset.filter(invoicee=invoicee)
        elif fieldname in is_missing:
            missing_Q |= Q(invoicee=None)

        if 'date_transacted' in is_missing:
            missing_Q |= Q(transaction__date_transacted=None)

        if filter_params.get('reimbursement_status') == 'is_reimburse':
            queryset = queryset.filter(
                transaction__transaction_expense__reimburse=True)
        elif filter_params.get('reimbursement_status') == 'no_reimburse':
            queryset = queryset.filter(
                Q(transaction__transaction_expense__reimburse=False) |
                Q(transaction__transaction_expense__reimburse=None))

        if (not filter_params.get('aircraft') and
                not filter_params.get('trip_date_range_start') and
                not filter_params.get('trip_date_range_end') and
                'tracked_object' in is_missing):
            missing_Q |= Q(tracked_object=None)

        def filter_by_expense(queryset, func, **kwargs):
            """
            Accepts a line item queryset, filters a queryset of Expenses
            associated with those line items via `func`, and returns
            the original line item queryset filtered to just those line items
            which are attached to the `func`-filtered expenses.
            """
            # Get expenses associated with these line items.
            expense_queryset = (models.Expense.objects
                                .filter(transaction__pk__in=
                                        queryset.values('transaction')))
            expense_queryset = func(expense_queryset, **kwargs)
            return queryset.filter(
                transaction__transaction_expense__in=expense_queryset)

        if filter_params.get('receipt_status') == 'no':
            queryset = queryset.filter(
                transaction__transaction_expense__no_receipt=True)
        elif filter_params.get('receipt_status') == 'has':
            queryset = filter_by_expense(queryset, self.filter_attachments)
        elif filter_params.get('receipt_status') == 'missing':
            queryset = filter_by_expense(
                queryset, self.filter_attachments, attachments=False)

        def exclude_expenses_with_payment(queryset):
            """
            Returns `queryset` filtered for Expenses without payment line item.
            """
            return queryset.exclude(
                transaction__lineitems__account__account_type__in=
                PAYMENT_TYPES)

        fieldname = 'account'
        paid_with = filter_params.get(fieldname)
        if paid_with:
            # Account is an asset or liability account (income and expense
            # are handled by the 'category' filter), used for the
            # payment/payable ledger entry.
            queryset = queryset.filter(
                transaction__lineitems__account=paid_with) \
                .distinct()
        elif fieldname in is_missing:
            # Exclude bills, "paid with" is for expenses.
            non_bill_queryset = queryset.exclude(
                transaction__transaction_type=
                financial_models.Transaction.BILL_TYPE
            )
            # Get expenses associated with these line items.
            expense_queryset = (models.Expense.objects
                                .filter(
                                    transaction__pk__in=
                                    non_bill_queryset.values('transaction')
                                ))
            expense_queryset = exclude_expenses_with_payment(expense_queryset)
            missing_Q |= Q(transaction__transaction_expense__in=
                           expense_queryset)

        fieldname = 'company'
        company_responsible = filter_params.get(fieldname)
        if company_responsible:
            # Company is associated with asset and liability accounts,
            # used for the payment/payable ledger entry.
            queryset = queryset.filter(
                transaction__lineitems__account__company=company_responsible)
        elif fieldname in is_missing:
            # Exclude expenses, "company responsible" is for bills.
            bill_queryset = queryset.exclude(
                transaction__transaction_type=
                financial_models.Transaction.EXPENSE_TYPE
            )
            # Get expenses associated with these line items.
            expense_queryset = (models.Expense.objects
                                .filter(
                                    transaction__pk__in=
                                    bill_queryset.values('transaction')
                                ))
            expense_queryset = exclude_expenses_with_payment(expense_queryset)
            missing_Q |= Q(transaction__transaction_expense__in=
                           expense_queryset)

        if missing_Q:
            queryset = queryset.filter(missing_Q).distinct()

        return queryset


class ExpenseInfo(Info):

    """
    A composition class providing access to expense functions (and urls)
    related to a transaction.
    """

    @staticmethod
    def match(obj):
        return isinstance(obj, models.Expense)

    def is_paid(self):
        """
        Calculate if an expense is paid.

        This function does not explicitly check that the transaction is an
        expense, but it only makes sense to use it on them.
        """
        if not self.obj.is_bill:
            return True

        if not self.obj.is_posted:
            # Un-posted expenses cannot be paid.
            return False

        # Calculate bills which have been paid off.
        total_paid = list(self.payments().aggregate(Sum('transaction__amount')).values())[0]
        return (total_paid or 0) >= self.obj.transaction.amount

    def payment_numbers(self):
        """
        A list of check numbers used to pay this expense.
        """
        if self.obj.is_bill:
            numbers = self.payments().values_list('check_number',
                                                  flat=True)
        else:
            numbers = [self.obj.check_number]
        return [_f for _f in numbers if _f]

    def payments(self):
        if not self.obj.is_posted:
            return models.Payment.objects.none()
        return self.obj.payments.select_related()

    def construct_url_key(self, name):
        """
        Return the correct url key for expenses.
        """
        return 'expense-%s' % name

    def get_absolute_url(self):
        return self.detail_url()

    def edit_url(self):
        return self.construct_url('edit')

    def memorized_url(self):
        return self.construct_url('memorized')

    def detail_url(self):
        return self.construct_url('detail')

    def delete_url(self):
        return self.construct_url('delete')

    def submit_url(self):
        return reverse('api-expenses-submit', args=[self.obj.pk])

    def post_url(self):
        return reverse('api-expenses-post', args=[self.obj.pk])

    def mark_as_paid_url(self):
        return self.construct_url('mark-as-paid')

    def is_proposed(self):
        return not self.obj.is_posted

    def overdue(self):
        if self.is_paid():
            return False
        return (self.obj.date_due and
                self.obj.date_due < datetime.date.today())

    def status(self):
        if self.obj.is_posted:
            return 'posted'
        elif self.obj.is_submitted:
            return 'pending'
        return 'draft'

    def get_payment_lineitem(self):
        return get_payment_lineitem(self.obj)

    def get_displayable_lineitems(self):
        from aviation.apps.expenses.views import LINEITEM_ORDERING
        return (self.obj.transaction.lineitems
                .filter(Q(account__isnull=True) |
                        ~Q(account__account_type__in=PAYMENT_TYPES))
                .order_by(*LINEITEM_ORDERING)
                )

    def lineitem_total(self):
        """
        Return the total of non-payment line item amounts.
        """
        total = list(self.get_displayable_lineitems().aggregate(Sum('amount')).values())[0] or 0
        return total

    def description(self):
        lineitem = self.get_payment_lineitem()
        if lineitem:
            return "paid to \"%s\" from [%s]" % (self.obj.payee,
                                                 lineitem.account)
        else:
            return "owed to \"%s\"" % self.obj.payee

    def description_json(self):
        desc = ""
        if self.obj.expensed_by:
            desc += str(self.obj.expensed_by)
        if self.obj.date_created:
            desc += " on %s" % date_format(self.obj.date_created)
        return desc

    def payee(self):
        return self.obj.payee

    def invoicees(self):
        """
        Returns list of all distinct invoicees in line items.
        """
        lineitems = self.get_displayable_lineitems()
        if lineitems:
            invoicees = [l.invoicee for l in lineitems if l.invoicee]
            return list(set(invoicees))
        return None

    def serialize(self):
        """
        Returns JSON representation of ExpenseInfo for API's needs.
        """
        people = [person.serialize() for person
                  in self.obj.get_collaborators()]
        line_items = [line_item.serialize()
                      for line_item in self.get_displayable_lineitems()]

        attachments = []
        for attachment in self.obj.attachments.all():
            if attachment.attachment_file:
                attachments.append(attachment.serialize())

        discussion_objects = Discussion.objects\
            .comments_for_object(self.obj)
        discussions = [discussion.serialize()
                       for discussion in discussion_objects]

        check_number = ''
        if self.obj.check_number != '0':
            check_number = self.obj.check_number

        data = {
            'id': self.obj.pk,
            'proposed': self.is_proposed(),
            'description': self.description_json(),
            'amount': currency(self.obj.transaction.amount),
            'expensed_by': self.obj.expensed_by.serialize(),
            'status': self.status(),
            'is_paid': self.is_paid(),
            'check_number': check_number,
            'payee': self.obj.payee,
            'entered_by': self.obj.created_by.serialize(),
            'line_items': line_items,
            'people': people,
            'attachments': attachments,
            'discussions': discussions,
            'reimburse': self.obj.reimburse,
            'memorized': self.obj.memorized,
            'no_receipt': self.obj.no_receipt,
            'memorized_name': self.obj.memorized_name
        }
        lineitem = get_payment_lineitem(self.obj)
        if lineitem:
            if self.obj.is_bill:
                data['account_unpaid'] = lineitem.account.serialize()
                data['date_due'] = date_format(self.obj.date_due)
            else:
                data['account'] = lineitem.account.serialize()
                data['date_paid'] = date_format(self.obj.date_paid)
        return data

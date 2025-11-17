from datetime import datetime, date

from django.db.models import F, Q, Sum
from django.db.models.functions import Length
from django.utils.timezone import *

from aviation.api.v1_2.serializers.review import ExecReviewSerializer
from aviation.apps.core.models import SystemComment
from aviation.apps.execreview import utils as execreview_utils
from aviation.apps.expenses.models import Expense
from aviation.apps.invoices.models import Invoice
from aviation.apps.discussions.utils import append_directed_discussions
from aviation.apps.financial.models import Transaction
from aviation.apps.discussions.models import Discussion
from aviation.apps.track.models import Category, TrackedObject
from aviation.apps.utils.db import MultiQuerySet

import logging

logger = logging.getLogger(__name__)

## doing an order by on related model fields doesnt work well with distinct.
## according to django docs it has unexpected behavior b/c it can alter
## the results ... what a pain when wanting to sort on directed discussions!!!


def get_expenses(profile):
    """
    Return expenses with uncleared directed discussions.
    Sort:
        - Drafts w/ directed discussions
        - Drafts
        - Expenses w/ directed discussions
        - Expenses
    """
    logger.info("Getting expense drafts")
    draft_queryset = (Expense.objects
                      .for_profile(profile).drafts()
                      .distinct()
                      .filter(transaction__transaction_type=
                              Transaction.EXPENSE_TYPE)
                      .filter(date_created__gte=datetime(2021, 6, 1))
                    #   .prefetch_related('discussions__mentions__profile')
                    #   .order_by('-date_created')
                      .select_related(
                          'expensed_by',
                          'expensed_by__user',
                          'expensed_by__user__identity')
                      )

    drafts = _sort_on_directed_discussions(draft_queryset, profile)

    logger.info("Getting expense submitted")
    submitted_queryset = (Expense.objects
                          .for_client(profile.client, include_drafts=False)
                          .distinct()
                          .submitted_not_posted()
                          .filter(transaction__transaction_type=
                                  Transaction.EXPENSE_TYPE)
                          .filter(date_created__gte=datetime(2021, 6, 1))
                          # .order_by('-date_submitted')
                        #   .filter(discussions__mentions__profile=profile,
                        #           discussions__mentions__date_cleared=None)
                        #   .prefetch_related('discussions__mentions__profile')
                          .select_related(
                              'expensed_by',
                              'expensed_by__user',
                              'expensed_by__user__identity')
                          )

    logger.info("Getting expense posted")
    posted_queryset = ((Expense.objects
                      .for_client(profile.client)
                      .posted()
                      .distinct()
                      .filter(transaction__transaction_type=
                              Transaction.EXPENSE_TYPE)
                      .filter(discussions__mentions__profile=profile,
                                  discussions__mentions__date_cleared=None)
                      .filter(id__in=(Discussion.objects
                             .filter(Q(date_due__isnull=False,
                                       date_completed__isnull=True)
                                     | Q(mentions__profile=profile,
                                         mentions__date_cleared=None))
                              .exclude(system_comment=SystemComment.EXECUTIVE_REVIEW_REQUESTED[0])
                              .annotate(path_len=Length('path'))
                              .exclude(path_len__lte=4)
                              .values_list('object_id', flat=True)))
                      .filter(date_created__gte=datetime(2021, 6, 1))
                      .prefetch_related('discussions__mentions__profile')
                      .select_related(
                           'expensed_by',
                           'expensed_by__user',
                           'expensed_by__user__identity')
                       ))

    logger.info("Joining results")
    expenses = _join_querysets(submitted_queryset, posted_queryset)
    expenses = _sort_on_directed_discussions(expenses, profile)
    # expenses = _sort_on_directed_discussions(submitted_queryset, profile)

    expenses = _join_querysets(drafts, expenses)
    for expense in expenses:
        if not expense.is_submitted:
            setattr(expense, 'always_show', True)

    return expenses

def get_expense_count(profile):
    """
    Return count of expenses with uncleared directed discussions.
    """
    logger.info("Getting expense draft count")
    draft_count = (Expense.objects
                      .for_profile(profile).drafts()
                      .distinct()
                      .filter(transaction__transaction_type=
                              Transaction.EXPENSE_TYPE)
                      .count()
                      )

    logger.info("Getting expense submitted count")
    submitted_count = (Expense.objects
                          .for_client(profile.client, include_drafts=False)
                          .distinct()
                          .submitted_not_posted()
                          .filter(transaction__transaction_type=
                                  Transaction.EXPENSE_TYPE,
                                #   discussions__mentions__profile=profile,
                                #   discussions__mentions__date_cleared=None,
                                  )
                          .count()
                          )

    # 2021-10-27T19:05:03 - INFO 2021-10-28 01:05:03,355 utils Getting expense posted count
    # 2021-10-27T19:06:55 - INFO 2021-10-28 01:06:55,143 utils Got expense posted count
    logger.info("Getting expense posted count")
    posted_count = ((Expense.objects
                      .for_client(profile.client)
                      .posted()
                      .distinct()
                      .filter(date_created__gte=datetime(2021, 6, 1))
                      .filter(transaction__transaction_type=Transaction.EXPENSE_TYPE)
                      .filter(discussions__mentions__profile=profile, discussions__mentions__date_cleared=None)
                      .filter(id__in=(Discussion.objects
                             .filter(Q(date_due__isnull=False,
                                       date_completed__isnull=True)
                                     | Q(mentions__profile=profile,
                                         mentions__date_cleared=None))
                              .exclude(system_comment=SystemComment.EXECUTIVE_REVIEW_REQUESTED[0])
                              .annotate(path_len=Length('path'))
                              .exclude(path_len__lte=4)
                              .values_list('object_id', flat=True)))
                       .count()
                       ))
    logger.info("Got expense posted count")

    return draft_count + submitted_count + posted_count

def _prune_exec_review_directed_discussions(items):
    ## if posted, only 1 direct discussion and it's exec review, remove it
    for item in list(items): # make copy of items so you can remove from it
        if item.is_posted and len(item.directed_discussions) == 1 and \
            item.directed_discussions[0].system_comment == \
            SystemComment.EXECUTIVE_REVIEW_REQUESTED[0]:
              items.remove(item)
    return items


def get_bills(profile):
    """
    Return unpaid bills and bills with uncleared directed discussions.
    Sort:
      - Drafts w/ directed discussions
      - Drafts
      - Bills w/ directed discussions
      - Bills
    """
    # Current profile's drafts.
    logger.info("Getting bill drafts")
    draft_queryset = (Expense.objects
                      .drafts(owner=profile)
                      .filter(transaction__transaction_type=
                              Transaction.BILL_TYPE)
                      .prefetch_related('discussions__mentions')
                      )

    drafts = _sort_on_directed_discussions(draft_queryset, profile)

    if profile.is_admin():
        # Admins should see all submitted, unposted bills.
        q_args = Q()
    else:
        # non-admins only see submitted bills with directed discussion.
        q_args = Q(discussions__mentions__profile=profile,
                   discussions__mentions__date_cleared=None)

    # Submitted bills with uncleared comments directed at current profile.
    logger.info("Getting bill submitted")
    submitted_queryset = (Expense.objects
                          .for_client(profile.client, include_drafts=False)
                          .submitted_not_posted()
                          .filter(transaction__transaction_type=
                                  Transaction.BILL_TYPE)
                          .filter(date_created__gte=datetime(2021, 6, 1))
                          .filter(q_args)
                          .prefetch_related('discussions__mentions')
                          )

    q_args = Q(discussions__mentions__profile=profile,
               discussions__mentions__date_cleared=None)

    # Only admins should see unpaid bills without directed discussions.
    if profile.is_admin():
        q_args |= Q(payments=None)

    logger.info("Getting bill posted")
    posted_queryset = (Expense.objects
                       .for_client(profile.client)
                       .posted()
                       .distinct()
                       .filter(transaction__transaction_type=
                               Transaction.BILL_TYPE)
                       .filter(date_created__gte=datetime(2021, 6, 1))
                       .filter(q_args)
                       .prefetch_related('discussions__mentions')
                       .prefetch_related('payments')
                       )

    # secondary sort criteria
    bills = MultiQuerySet(
        [submitted_queryset, posted_queryset],
        order_by=('-date_submitted',)
    )
    # primary sort
    bills = _sort_on_directed_discussions(list(bills), profile)

    bills = _join_querysets(drafts, bills)

    # add 'always_show' attr for specific cases
    for bill in bills:
        if not bill.is_submitted:
            setattr(bill, 'always_show', True)
        elif profile.is_admin():
            if not bill.is_posted or \
                    (bill.is_posted and not bill.payments.count()):
                setattr(bill, 'always_show', True)

    return bills

def get_bill_count(profile):
    """
    Return count of unpaid bills and bills with uncleared directed discussions.
    """
    # Current profile's drafts.
    logger.info("Getting draft bill count")
    draft_count = Expense.objects\
                      .drafts(owner=profile)\
                      .filter(transaction__transaction_type=
                              Transaction.BILL_TYPE)\
                      .count()

    if profile.is_admin():
        # Admins should see all submitted, unposted bills.
        q_args = Q()
    else:
        # non-admins only see submitted bills with directed discussion.
        q_args = Q(discussions__mentions__profile=profile,
                   discussions__mentions__date_cleared=None)

    # Submitted bills with uncleared comments directed at current profile.
    logger.info("Getting submitted bill count")
    submitted_count = (Expense.objects
                          .for_client(profile.client, include_drafts=False)
                          .submitted_not_posted()
                          .filter(q_args,
                                  transaction__transaction_type=
                                  Transaction.BILL_TYPE)
                          .count())

    q_args = Q(discussions__mentions__profile=profile,
               discussions__mentions__date_cleared=None)

    # Only admins should see unpaid bills without directed discussions.
    if profile.is_admin():
        q_args |= Q(payments=None)

    logger.info("Getting posted bill count")
    posted_count = (Expense.objects
                       .for_client(profile.client)
                       .posted()
                       .distinct()
                       .filter(q_args,
                               transaction__transaction_type=
                               Transaction.BILL_TYPE)
                       .count())

    return draft_count + submitted_count + posted_count


def get_invoices(profile):
    """
    Return late and draft invoices and invoices with uncleared
    directed discussions.
    """
    queryset = Invoice.objects.for_client(profile.client)

    logger.info("Getting invoices")
    base_queryset = (queryset
                     .filter(void=None, transaction__amount__gt=0)
                     .filter(date_created__gte=datetime(2021, 6, 1))
                     .select_related('transaction')
                     .prefetch_related('billing_to',
                                       'billing_from',
                                       'discussions__mentions__profile')
                     )

    invoice_mention_queryset = base_queryset\
        .filter(discussions__mentions__profile=profile,
                discussions__mentions__date_cleared=None)\
        .distinct()

    # Admins also view draft and late invoices.
    if profile.is_admin():
        admin_queryset = base_queryset\
            .annotate(amount_paid=Sum('collections__transaction__amount'))\
            .exclude(pk__in=invoice_mention_queryset.values_list(
                'pk', flat=True))\
            .filter(
                # Draft
                Q(transaction__date_transacted=None) |
                # Late
                (
                    Q(transaction__posted=True,
                      date_due__lt=now(),
                      date_due__isnull=False)
                    &
                    (
                        Q(transaction__amount__gt=F('amount_paid')) |
                        Q(amount_paid=None)
                    )
                ) |
                # Unpaid
                (
                    Q(transaction__posted=True,
                      date_due__gte=now(),
                      date_due__isnull=False)
                    &
                    (
                        Q(transaction__amount__gt=F('amount_paid')) |
                        Q(amount_paid=None)
                    )
                )
            )

        # This block of code replaces the order_by clause to MultiQuerySet
        # http://en.wikipedia.org/wiki/Schwartzian_transform

        # decorate
        invoices = [(i.billing_to.name if i.billing_to else '',
                     # a hack so that we can sort the posted
                     # flag in ASC order, thus not having to do extra
                     # sorting passes / hacks
                     0 if i.transaction.is_posted else 1,
                     # a hack - treating None as a date in the past so
                     # Python won't complain about the comparison
                     i.date_due or date(1981, 8, 1),
                     i.date_created,
                     i)
                    for i in list(invoice_mention_queryset) +
                             list(admin_queryset)
                    ]
        # sort
        invoices = sorted(invoices)
        #undecorate
        invoices = [invoice for _, _, _, _, invoice in invoices]

    else:
        invoices = \
            invoice_mention_queryset.order_by(
                'billing_to__name',
                '-transaction__posted',  # Posted precedes Draft
                'date_due',
                'date_created',
            )

    invoices = append_directed_discussions(invoices, profile)

    # Check if always_show needs to be applied
    #
    # ** This block needs to be run after append_directed_discussions()
    #    otherwise `always_show` gets lost
    processed_invoices = []
    for invoice in invoices:
        if str(invoice.status) in ('Late', 'Draft', 'Unpaid'):
            setattr(invoice, 'always_show', True)
        processed_invoices.append(invoice)
    return processed_invoices

def get_invoice_count(profile):
    """
    Return count of late and draft invoices and invoices with uncleared
    directed discussions.
    """
    logger.info("Getting invoice count")
    base_queryset = (Invoice.objects
                     .for_client(profile.client)
                     .filter(void=None, transaction__amount__gt=0)
                    )

    invoice_mention_queryset = (base_queryset
        .filter(discussions__mentions__profile=profile,
                discussions__mentions__date_cleared=None)
        .distinct())

    # Admins also view draft and late invoices.
    if profile.is_admin():
        admin_queryset_count = (base_queryset
            .annotate(amount_paid=Sum('collections__transaction__amount'))
            .exclude(pk__in=invoice_mention_queryset.values_list(
                'pk', flat=True))
            .filter(
                # Draft
                Q(transaction__date_transacted=None) |
                # Late
                (
                    Q(transaction__posted=True,
                      date_due__lt=now(),
                      date_due__isnull=False)
                    &
                    (
                        Q(transaction__amount__gt=F('amount_paid')) |
                        Q(amount_paid=None)
                    )
                ) |
                # Unpaid
                (
                    Q(transaction__posted=True,
                      date_due__gte=now(),
                      date_due__isnull=False)
                    &
                    (
                        Q(transaction__amount__gt=F('amount_paid')) |
                        Q(amount_paid=None)
                    )
                )
            )
            .count())

        invoices_count = admin_queryset_count + invoice_mention_queryset.count()

    else:
        invoices_count = invoice_mention_queryset.count()

    return invoices_count


def get_trips(profile):
    """
    Return trips with uncleared directed discussions.
    Sort:
      - unplanned trips directed discussions
      - planned trips directed discussions
    """

    logger.info("Getting trips")
    # trips without a start date
    try:
      category=Category.objects.get(slug='trip')
    except Category.DoesNotExist:
      category=Category.objects.create(slug='trip')

    trips = []
    if profile is not None:
        # The way it was done before:
        # trips = (TrackedObject.objects
        #          .for_client(profile.client)
        #          .active()
        #          .filter(category=category)
        #          .filter(discussions__mentions__profile=profile,
        #                  discussions__mentions__date_cleared=None)
        #          .prefetch_related('discussions__mentions')
        #          .distinct()
        #          )
        trips = (TrackedObject.objects
                 .for_client(profile.client)
                 .active()
                 .filter(
                    Q(category=category) |
                    (Q(discussions__mentions__profile=profile) & Q(discussions__mentions__date_cleared=None))
                 )
                 .prefetch_related('discussions__mentions')
                 .distinct()
                 .order_by('date_added')
                 .reverse())

    return _sort_on_directed_discussions(trips, profile)

def get_trip_count(profile):
    """
    Return count of trips with uncleared directed discussions.
    """
    logger.info("Getting trip count")
    # trips without a start date
    try:
      category=Category.objects.get(slug='trip')
    except Category.DoesNotExist:
      category=Category.objects.create(slug='trip')
    #     Old way it was done
    # trips = TrackedObject.objects\
    #          .for_client(profile.client)\
    #          .active()\
    #          .filter(category=category,
    #                  discussions__mentions__profile=profile,
    #                  discussions__mentions__date_cleared=None)\
    #          .distinct()\
    #          .count()
    trips = TrackedObject.objects.\
        for_client(profile.client)\
        .active()\
        .filter(
            Q(category=category) |
            (Q(discussions__mentions__profile=profile) & Q(discussions__mentions__date_cleared=None))
         )\
        .prefetch_related('discussions__mentions')\
        .distinct()\
        .count()

    return trips


def get_review(profile):
    print("get_review")
    review_qs = execreview_utils.get_review_queryset(profile)
    unapproved_count = get_review_unapproved_count(profile)
    serialized = ExecReviewSerializer(review_qs[:300],
                                      many=True,
                                      context={'profile': profile})
    print("serialized.data")
    return serialized.data, unapproved_count

def get_review_unapproved_count(profile):
    return execreview_utils.get_review_unapproved_count(profile)


def _sort_on_directed_discussions(items, profile):
    items = items if isinstance(items, list) else list(items)
    return sorted(
        append_directed_discussions(items, profile),
        key=lambda x: x.directed_discussions[0].date_submitted \
                        if hasattr(x, 'directed_discussions') and \
                            len(x.directed_discussions) > 0 \
                        ## hack to push down in list
                         else make_aware(datetime(2000, 1, 1), timezone=get_current_timezone()),
        reverse=True
    )

def _join_querysets(*query_sets):
    all_items = []
    for query in query_sets:
        if isinstance(query, list):
            all_items = all_items + query
        else:
            all_items = all_items + list(query)

    return all_items

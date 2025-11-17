from decimal import Decimal
import json
from re import sub

from django.db.models import Q
from django.utils.safestring import mark_safe
from django.utils.translation import gettext

from aviation.apps.core.utils import Info, case_insensitive_sort
from aviation.apps.financial import models


def accounts_json(accounts, tracked_objects):
    """
    Return a dictionary with JavaScript objects useful for filtering an
    accounts list based on containing a list of tracked objects
    """
    top_accounts = accounts.filter(categories=None)
    global_accounts = [str(i) for i in
                       top_accounts.values_list('pk', flat=True)]

    trackedobj_accounts = {}
    # select accounts by category
    through = {}
    opts = models.Account._meta
    through = {}
    for account_pk, category_pk in opts.get_field('categories').rel\
                .through.objects.filter(account__in=list(accounts))\
                .values_list('account', 'category'):
        through.setdefault(category_pk, []).append(str(account_pk))
    if through:
        for obj in tracked_objects:
            association_pk = obj.ancestor().category.pk
            if association_pk in through:
                trackedobj_accounts[obj.pk] = through[association_pk]

    return {
        'trackedobj_accounts_json': mark_safe(json.dumps(trackedobj_accounts)),
        'global_accounts_json': mark_safe(json.dumps(global_accounts)),
    }


def get_accounts(qs):
    """
    Return a list containing a specific type of accounts, ordered
    appropriately.

    Assets ordering
        Bank accounts (alphabetical),
        Accounts receivable (alphabetical),
        Other Assets (alphabetical).

    Liabilities ordering
        Accounts payable (alphabetical),
        Credit Cards (alphabetical),
        Other Liability (alphabetical).

    Equity (or any other) ordering
        Alphabetical order by title.
    """
    accounts = list(qs)

    sort_account_order = (
        # Assets
        models.Account.BANK_TYPE,
        models.Account.RECEIVABLE_TYPE,
        models.Account.OTHER_ASSET_TYPE,
        # Liabilities
        models.Account.PAYABLE_TYPE,
        models.Account.CREDIT_CARD_TYPE,
        models.Account.OTHER_LIABILITY_TYPE,
        # Categories
        models.Account.INCOME_TYPE,
        models.Account.EXPENSE_TYPE,
    )

    def sort_account(account):
        """
        Return a key which will allow for the expected sorting of accounts.
        """
        try:
            index = sort_account_order.index(account.account_type)
        except ValueError:
            index = 999

        if hasattr(account, 'lower_title'):
            title = account.lower_title
        else:
            title = account.title

        return (index, title)

    accounts.sort(key=sort_account)
    return accounts


def get_accounts_with_types(awarnys_client, account_types):
    """
    Returns list of accounts, grouped by company.
    [
      {'id': '1',
       'name': 'Example Company',
       'accounts': [
          {'id': '1',
           'name': 'Bank Acct',
          }
        ]
       }
    ]
    Leverages the fact that account_qs is ordered by 'company',
    therefore we can implicitly assume accounts are pre-grouped
    by their related company during iteration.
    """
    account_qs = (models.Account.objects
                  .for_client(awarnys_client)
                  .active()
                  .order_by('company')
                  .filter(account_type__in=account_types)
                  .filter(company__isnull=False)
                  )

    company_list = []

    # hold reference for when company changes
    current_company = None
    for account in account_qs:
        # next company from sorted accounts
        if current_company != account.company:
            current_company = account.company
            company_dict = {
                'id': current_company.id,
                'name': current_company.name
            }
            company_list.append(company_dict)
        # initialize empty accounts list, or add another
        company_dict.setdefault('accounts', [])\
            .append(account.serialize())
    return company_list


def setup_account_depth(accounts):
    """
    Return a list of accounts as two-part tuples ordered by their recursive
    location.

    The first part of the tuple is the depth of the account, the
    second is the account instance itself.

    For example, say there are three accounts: A, B and C.
    C is a child of A and the queryset order is currently by name.
    Calling ``with_depth(qs)`` will return::

        [(0, A), (1, C), (0, B)]
    """
    children = {}
    top = []
    for account in accounts:
        if account.parent_id:
            parent = children.setdefault(account.parent_id, [])
            parent.append(account)
        else:
            top.append(account)

    all_accounts = []

    def flatten(accounts, depth=0):
        for account in accounts:
            all_accounts.append((depth, account))
            if account.pk in children:
                flatten(children[account.pk], depth + 1)

    flatten(top)
    return all_accounts


def get_category_qs(client):
    """
    Return a queryset of income and expense accounts belonging to a client.
    """
    return (models.Account.objects
            .for_client(client)
            .active()
            .filter(
                Q(account_type=models.Account.EXPENSE_TYPE) |
                Q(account_type=models.Account.INCOME_TYPE))
            .extra(select={
                'lower_title': 'lower("financial_account"."title")'})
            .order_by('lower_title')
            )


def get_categories(client, queryset=None, income=True, expense=True):
    """
    Get a list of allowed categories and format for usage in a json
    data type.
    """
    income_categories = []
    expense_categories = []
    allowed_categories = []

    categories = get_category_qs(client) if not queryset else queryset

    for category in categories:
        if expense and category.account_type == models.Account.EXPENSE_TYPE:
            expense_categories.append(
                {'id': category.id, 'title': category.full_title()}
            )
        elif income and category.account_type == models.Account.INCOME_TYPE:
            income_categories.append(
                {'id': category.id, 'title': category.full_title()}
            )

    if income:
        allowed_categories.append(
            {'name': gettext('Income'),
             'items': case_insensitive_sort(income_categories)}
        )
    if expense:
        allowed_categories.append(
            {'name': gettext('Expense'),
             'items': case_insensitive_sort(expense_categories)}
        )

    return allowed_categories


class AccountInfo(Info):

    """
    Composition class with Account-related methods.
    """

    @staticmethod
    def match(obj):
        """
        Only match accounts.
        """
        return isinstance(obj, models.Account)

    def __unicode__(self):
        """
        If the account is related to a company, include that in the output.
        """
        if self.obj.company:
            return '{0} > {1}'.format(self.obj.company, self.obj)
        return str(self.obj)

    def __str__(self):
        """
        If the account is related to a company, include that in the output.
        """
        if self.obj.company:
            return '{0} > {1}'.format(self.obj.company, self.obj)
        return str(self.obj)


def get_company_name(account, default=''):
    """
    A simple utility that gets the Account's company name, falling back to a
    default value if the account has no company.
    """
    if not account.company:
        return default
    return account.company.name


def normalize_amount(amount_str):
    """
    Utility that converts user-supplied amounts to format
    acceptable for Decimal
    """
    # strip out anything not a number or decimal point
    clean = sub(r'[^-\d.]', '', amount_str)
    # strip extraneous decimal places
    if '.' in clean and (len(clean) - (clean.index('.') + 1) > 2):
        clean = clean[:clean.index('.') + 3]
    return Decimal(clean)

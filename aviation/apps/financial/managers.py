from django.db import models
from django.db.models import Q
from aviation.apps.account import models as client_models
from aviation.apps.account.utils import get_profile_permissions
from aviation.apps.utils.db import CustomQuerySetMixin, ActiveFilterMixin


class AccountQuerySet(models.query.QuerySet, ActiveFilterMixin):

    def top_level(self):
        """
        Filter the queryset to only contain top-level accounts (i.e. those with
        no parent).
        """
        return self.filter(parent=None)

    def searchable(self):
        """
        Makes the objects available for live filtering.
        """
        return self.top_level()

    def with_depth(self):
        """
        Return a list of accounts as two-part tuples ordered by their recursive
        location.

        The first part of the tuple is the depth of the account, the
        second is the account instance itself.

        For example, say there are three accounts: A, B and C.
        C is a child of A and the queryset order is currently by name.
        Calling ``qs.with_depth`` will return::

            [(0, A), (1, C), (0, B)]
        """
        children = {}
        top = []
        for account in self:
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

    def categories(self):
        """
        Return a QuerySet of accounts that do not have an associated company.
        These account types are referred to on the front end as 'categories'.
        """
        return self.filter(company=None)

    def for_client(self, client):
        """
        Return a QuerySet of accounts which are associated with the
        specified Client.
        """
        assert isinstance(client, client_models.Client)
        qs = self.filter(client=client)
        return qs

    def active(self):
        return self.filter(active=True)


class AccountManager(CustomQuerySetMixin, models.Manager):
    AUTO_EQUITY_NAME = 'Opening Balance Equity'
    query_set_class = AccountQuerySet

    def get_auto_equity(self, client):
        """
        Get (or create) the auto equity account used for initial balances.
        """
        from aviation.apps.financial.models import Account
        return self.get_or_create(
            client=client,
            title=self.AUTO_EQUITY_NAME,
            account_type=Account.EQUITY_TYPE,
        )[0]


class TransactionQuerySet(models.query.QuerySet):

    pass


class TransactionManager(CustomQuerySetMixin, models.Manager):

    query_set_class = TransactionQuerySet


class LineItemQuerySet(models.query.QuerySet):

    pass

class LineItemManager(CustomQuerySetMixin, models.Manager):

    query_set_class = LineItemQuerySet

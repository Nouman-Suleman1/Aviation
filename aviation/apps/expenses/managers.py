from django.db import models
from django.db.models import Q

from aviation.apps.account import models as client_models
from aviation.apps.account.utils import get_profile_permissions
from aviation.apps.utils.db import CustomQuerySetMixin


"""
Expense managers
"""


class ExpenseQuerySet(models.query.QuerySet):
    """
    Expense query set class, used to allow chaining
    of custom methods.
    """

    def for_client(self, client, include_drafts=False):
        """
        Limits the expenses to those belonging to a specific client.
        :param client: The :class:`~.client.models.Client` that profiles must
            belong to.
        """
        assert isinstance(client, client_models.Client)
        qs = self.filter(client=client)
        if not include_drafts:
            qs = qs.exclude_drafts()
        return qs

    def for_profile(self, profile):
        """
        Returns a queryset of Expenses ``profile`` can view.
        """
        assert isinstance(profile, client_models.ClientProfile)
        qs = self.for_client(client=profile.client, include_drafts=True)
        has_perm = get_profile_permissions(profile, "view")
        if not has_perm:
            return qs.associated_only(profile)
        return qs.exclude_drafts(except_profile=profile)

    def drafts(self, owner=None):
        """
        Filter a queryset of expenses to unsubmitted drafts.

        Specify owner to include expenses which the user is a collaborator on.
        """
        qs = self.filter(date_submitted=None)
        if owner:
            qs = qs.associated_only(owner)
        return qs

    def exclude_drafts(self, except_profile=None):
        """
        Return queryset of submitted expenses, with the
        (optional) inclusion of drafts from a particular profile.

        :param except_profile: Don't exclude drafts associated with this
            client profile.
        """
        filter_ = ~Q(date_submitted=None)
        if except_profile:
            return self.associated_only(except_profile, filter_)
        return self.filter(filter_)

    def associated_only(self, profile, alternative_filter=None):
        """
        Limits the queryset to expenses associated with ``profile``.

        :param alternative_filter: Pass a Q object to broaden the standard
            profile check filters.
        """
        alternative_filter = alternative_filter or Q()
        return self.filter(
            alternative_filter |
            Q(created_by=profile) |
            Q(expensed_by=profile) |
            Q(collaborate_owner=profile) |
            Q(collaborators=profile)
        ).distinct()

    def submitted(self):
        """
        Filter a queryset of expenses to non-drafts.
        """
        return self.exclude_drafts()

    def submitted_not_posted(self):
        """
        Filter a queryset of expenses to submitted but not posted.
        """
        return self.filter(~Q(date_submitted=None),
                           transaction__posted=False)

    def posted(self):
        return self.exclude(transaction__posted=False)


class ExpenseManager(CustomQuerySetMixin, models.Manager):
    query_set_class = ExpenseQuerySet


class PayeeQuerySet(models.query.QuerySet):

    """
    Payee query set class, used to allow chaining
    of custom methods.
    """

    def get_names(self):
        """
        Return a flat ValuesListQuerySet containing payee names.
        """
        return self.values_list('name', flat=True).distinct()

    def for_profile(self, profile):
        """
        Return a QuerySet containing payees which a specific profile has access
        to view.
        """
        has_perm = get_profile_permissions(profile, 'view')

        if not has_perm:
            return self.none().values_list()

        return self.for_client(profile.client)

    def for_client(self, client):
        """
        Return a QuerySet containing payees associated with a specified Client.
        """
        assert isinstance(client, client_models.Client)
        return self.filter(client=client)


class PayeeManager(CustomQuerySetMixin, models.Manager):
    query_set_class = PayeeQuerySet

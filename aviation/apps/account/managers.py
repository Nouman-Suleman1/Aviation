from django.db import models

from aviation.apps.utils.db import CustomQuerySetMixin, ActiveFilterMixin


class ClientProfileQuerySet(models.query.QuerySet, ActiveFilterMixin):
    """
    A queryset for the ClientProfile model.
    """

    def active_only(self):
        """
        Filter the queryset to only contain active profiles.
        """
        return self.filter(active=True)

    def searchable(self):
        """
        Returns the profiles available for live filtering.
        """
        return self.active_only()

    def for_client(self, client, permission=None):
        """
        Limits the profiles to those belonging to a specific client.

        Can also be used to further limit the results by permission.

        :param client: The :class:`~.client.models.Client` that profiles must
            belong to.
        :param permission: An optional string containing a specific permission
            to further limit the results to.
        """
        from aviation.apps.account.models import Client
        assert isinstance(client, Client)
        qs = self.filter(client=client)
        if permission:
            qs = qs.with_permission(permission)
        return qs

    def with_permission(self, permission=None):
        return self.filter(_permissions__icontains=permission)


class ClientProfileManager(CustomQuerySetMixin, models.Manager):
    use_for_related_fields = True
    query_set_class = ClientProfileQuerySet

"""
Subscription managers
"""
from django.db import models

from aviation.apps.utils.db import CustomQuerySetMixin


class SubscriptionQuerySet(models.query.QuerySet):
    """
    Subscription custom query set
    """
    def for_client(self, client):
        """
        Retrieve subscriptions for a given client
        """
        from aviation.apps.account.models import Client

        assert isinstance(client, Client)
        return self.filter(client=client)


class SubscriptionManager(CustomQuerySetMixin, models.Manager):
    use_for_related_fields = True
    query_set_class = SubscriptionQuerySet

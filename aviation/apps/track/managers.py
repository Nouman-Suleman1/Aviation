from django.db import models
from aviation.apps.account.models import Client, ClientProfile
from aviation.apps.utils.db import CustomQuerySetMixin, ActiveFilterMixin


class TrackedObjectQuerySet(models.query.QuerySet, ActiveFilterMixin):

    def top_level(self):
        """
        Filter the queryset to only contain top-level tracked objects (i.e.
        those with no parent).
        """
        return self.filter(parent=None)

    def searchable(self):
        """
        Makes the objects available for live filtering.
        """
        return self.top_level()

    def for_client(self, client):
        """
        Return a QuerySet of tracked objects associated with `client`.
        """
        assert isinstance(client, Client)
        qs = self.filter(client=client)
        return qs

    def active(self):
        return self.filter(active=True)


class TrackedObjectManager(CustomQuerySetMixin, models.Manager):
    query_set_class = TrackedObjectQuerySet


class CategoryQuerySet(models.query.QuerySet):

    def top_level(self):
        """
        Filter the queryset to only contain top-level categories.
        """
        return self.filter(top_category=True)

    def searchable(self):
        """
        Makes the objects available for live filtering.
        """
        return self.top_level()

    def get_by_natural_key(self, slug):
        return self.get(slug=slug)


class CategoryManager(CustomQuerySetMixin, models.Manager):
    query_set_class = CategoryQuerySet

    def get_by_natural_key(self, slug):
        return self.get(slug=slug)

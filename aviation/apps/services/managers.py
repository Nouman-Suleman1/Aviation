"""
Subscription managers
"""

from django.conf import settings
from django.db import models
from django.template.defaultfilters import slugify

from aviation.apps.utils.db import CustomQuerySetMixin


class ServiceLevelQuerySet(models.query.QuerySet):
    """
    Subscription custom query set
    """
    def active(self, category_group=None):
        """
        Retrieve subscriptions for a given client
        """
        from aviation.apps.track.models import CategoryGroup
        if category_group:
            assert isinstance(category_group, CategoryGroup)
        else:
            category_group = CategoryGroup.objects.get(name='Primary')

        return self.distinct()\
            .filter(active=True)\
            .filter(vertical=category_group)


class ServiceLevelManager(CustomQuerySetMixin, models.Manager):
    use_for_related_fields = True
    query_set_class = ServiceLevelQuerySet

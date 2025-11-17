"""
Utility to create chainable manager / queryset combos.

Usage::

    from django.db import models
    from myproject.utils.db import CustomQuerySetMixin


    class MyQuerySet(models.query.QuerySet):

        def top_level(self):
            return self.filter(top_category=True)


    class MyManager(CustomQuerySetMixin, models.Manager):
        query_set_class = MyQuerySet
"""


class CustomQuerySetMixin(object):
    """
    A Manager mixin which allows easy access to methods of a custom QuerySet.

    Subclasses must provide a :attr:`query_set_class` attribute.
    """
    bad_query_set_methods = ('delete',)

    def get_query_set(self):
        return self.query_set_class(self.model, using=self._db)

    def __getattr__(self, name):
        try:
            return getattr(super(CustomQuerySetMixin, self), name)
        except AttributeError:
            if not hasattr(self.query_set_class, name) or \
                    name in self.bad_query_set_methods + ('__getstate__',):
                raise
            return getattr(self.get_query_set(), name)

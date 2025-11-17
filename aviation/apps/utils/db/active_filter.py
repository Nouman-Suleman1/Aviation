from django.db import models

class ActiveFilterMixin(object):
    """
    A QuerySet mixin which allows obtaining a queryset
    of 'active' objects, including specific inactive
    instances if needed.
    """

    def active_for_client(self, client, include=[]):
        """
        Return queryset of active objects for specified
        client, including any objects whose PK is in
        `include` regardless of active status as long as
        they are part of the same client.

        Requires an existing .for_client() method.
        """
        queryset = self.for_client(client)
        q_args = models.Q(active=True)
        q_args |= models.Q(pk__in=include)
        return queryset.filter(q_args)

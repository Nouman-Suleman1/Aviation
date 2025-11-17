from treebeard import mp_tree

from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from django.db import models

from aviation.apps.utils.db import CustomQuerySetMixin


class DiscussionQuerySet(mp_tree.MP_NodeQuerySet):

    def get_latest(self, querysets, limit=3):
        """
        Returns a list containing the most recent Discussion (singular!)
        associated with each object in the `querysets` iterable of querysets,
        limited to the most recent `limit` items.
        """
        dates = set()

        for queryset in querysets:
            ct = ContentType.objects.get_for_model(queryset.model)
            latest = self.filter(content_type=ct, object_id__in=queryset)\
                .filter(depth__gt=1)\
                .values('object_id').annotate(d=models.Max('date_submitted'))\
                .order_by('-d').distinct()[:limit]
            dates.update([values['d'] for values in latest])

        if not dates:
            return self.none()

        dates = list(dates)
        dates.sort()
        dates.reverse()
        dates = dates[:limit]

        return self.filter(date_submitted__in=dates)[:limit]

    def directed_at_profile(self, profile):
        """
        Return queryset of un-acknowledged discussions directed at `profile`.
        """
        return self.filter(mentions__profile=profile,
                           recipients__date_cleared=None)\
               .order_by('-date_submitted')

    def comments_for_object(self, obj):
        """
        Returns all discussions associated with `obj`.
        """
        object_type = ContentType.objects.get_for_model(obj)
        return self.filter(
            content_type__pk=object_type.pk,
            object_id=obj.pk,
            depth__gt=1,
        ).order_by('-date_submitted')

    def get_add_url(self, obj):
        """
        Returns the "add discussion" url for an object.
        """
        if not isinstance(obj, models.Model):
            return None
        object_type = ContentType.objects.get_for_model(obj)
        return reverse('discussion-add',
            kwargs={'ctype': object_type.pk, 'pk': obj.pk})


class DiscussionManager(CustomQuerySetMixin, models.Manager):
    """
    Model manager for the Discussion Model
    """
    query_set_class = DiscussionQuerySet

    def comments_for_object(self, obj):
        """
        Returns all discussions associated with `obj`.
        """
        object_type = ContentType.objects.get_for_model(obj)
        return self.filter(
            content_type__pk=object_type.pk,
            object_id=obj.pk,
            depth__gt=1,
        ).order_by('-date_submitted')

    def get_add_url(self, obj):
        """
        Returns the "add discussion" url for an object.
        """
        if not isinstance(obj, models.Model):
            return None
        object_type = ContentType.objects.get_for_model(obj)
        return reverse('discussion-add',
            kwargs={'ctype': object_type.pk, 'pk': obj.pk})

import datetime

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from aviation.apps.notifications.context_managers import SwitchLanguage
from aviation.apps.account import models as client_models
from aviation.apps.utils.db import CustomQuerySetMixin


class MessageQuerySet(models.query.QuerySet):

    def for_profile(self, profile):
        """
        Return a queryset of messages for a single client profile.
        """
        assert isinstance(profile, client_models.ClientProfile)
        return self.filter(profile=profile)

    def unread(self):
        """
        Return a queryset of unread messages.
        """
        return self.filter(read=False)

    def queue(self, important_backlog=None, backlog=None):
        """
        Return a queryset of unsent messages that should be sent.
        """
        if important_backlog is None:
            important_backlog = datetime.timedelta(hours=0)
        important_date = timezone.now() - important_backlog
        if backlog is None:
            backlog = datetime.timedelta(
                minutes=settings.NOTIFICATIONS_QUEUE_MINS)
        other_date = timezone.now() - backlog

        return self.filter(date_sent=None).filter(
            (Q(important=True) & Q(date_created__lte=important_date)) |
            (Q(important=False) & Q(date_created__lte=other_date))
        )


class Message(CustomQuerySetMixin, models.Manager):
    query_set_class = MessageQuerySet

    def notify(self, profile, text, mapping=None, **kwargs):
        """
        Queue a notification message for a profile.

        :param profile: An awarnys ``ClientProfile``.
        :param text: The message, usually be a lazy_gettext string.
        :param mapping: Any mapping options to be passed to the message.
        """
        if not mapping:
            mapping = {}
        with SwitchLanguage(profile):
            text = text % mapping
        return self.create(profile=profile, text=text, **kwargs)

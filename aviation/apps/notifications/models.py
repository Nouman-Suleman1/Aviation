from django.db import models
from django.urls import reverse
from django.utils import timezone

from aviation.apps.notifications import managers


class Message(models.Model):
    """
    A notification message to a client profile.
    """
    profile = models.ForeignKey('account.ClientProfile', on_delete=models.PROTECT)
    text = models.TextField()
    read = models.BooleanField(default=False)
    important = models.BooleanField(default=False)
    date_sent = models.DateTimeField(null=True, blank=True)
    date_created = models.DateTimeField(default=timezone.now)
    url = models.CharField(max_length=255)

    objects = managers.Message()

    class Meta:
        app_label = 'notifications'
        ordering = ('-date_created',)

    def __unicode__(self):
        """
        Return the profile and the message.
        """
        return "{0}: {1}".format(self.profile, self.text)

    def __str__(self):
        """
        Return the profile and the message.
        """
        return "{0}: {1}".format(self.profile, self.text)

    def get_absolute_url(self):
        return reverse('notification-url', args=[self.pk])

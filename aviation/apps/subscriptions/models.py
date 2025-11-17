"""
Subscription models
"""

from django.db import models
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _

from aviation.apps.account.models import Client
from aviation.apps.identities.models import Identity
from aviation.apps.services import models as service_models


class Subscription(models.Model):
    """
    Represents a client's Awarnys subscription
    """
    client = models.OneToOneField(Client, on_delete=models.PROTECT)
    level = models.ForeignKey(service_models.ServiceLevel, on_delete=models.PROTECT)

    # meta data
    created_by = models.ForeignKey(Identity, on_delete=models.PROTECT)
    date_created = models.DateTimeField(_('date created'), default=now)
    active = models.BooleanField(_('active'), default=True)

    def __unicode__(self):
        """
        Unicode representation of the object
        """
        return "{0} Subscription for {1}".format(self.client, self.level)

    def __str__(self):
        """
        Unicode representation of the object
        """
        return "{0} Subscription for {1}".format(self.client, self.level)

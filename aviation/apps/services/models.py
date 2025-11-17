"""
Awarnys Service Models

Defines service levels
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from aviation.apps.track.models import CategoryGroup
from .managers import ServiceLevelManager


class ServiceLevel(models.Model):
    """
    Instances of
    """
    NO = 0
    YES = 1

    CHOICES = (
        (NO, _('No')),
        (YES, _('Yes'))
    )

    name = models.CharField(
        _('name'), max_length=100,
        help_text=_('eg: Solo Flier'))
    active = models.BooleanField(_('active'), default=True)
    vertical = models.ForeignKey(CategoryGroup, on_delete=models.PROTECT)

    # boolean permissions
    invoicing = models.IntegerField(
        _('invoicing'), choices=CHOICES, default=YES)
    multiple_companies = models.IntegerField(
        _('multiple_companies'), choices=CHOICES, default=YES)

    objects = ServiceLevelManager()

    def __unicode__(self):
        return "{0} - {1}".format(self.vertical, self.name)

    def __str__(self):
        return "{0} - {1}".format(self.vertical, self.name)

    class Meta:
        app_label = 'services'
        ordering = ('id', )

    @property
    def has_invoicing(self):
        return self.invoicing == self.YES

    @property
    def multiple_companies_allowed(self):
        return self.multiple_companies == self.YES

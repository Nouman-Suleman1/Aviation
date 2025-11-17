from django.utils import timezone
from django.db import models
from django.db.utils import IntegrityError

from aviation.apps.account import models as core_models
from aviation.apps.core.utils import get_location_model_applabel


MRU_COUNT = 10


class MRULocation(models.Model):
    """
    """

    client = models.ForeignKey(core_models.Client, on_delete=models.DO_NOTHING)
    location = models.ForeignKey(
        get_location_model_applabel(),
        blank=True,
        null=True,
        related_name='mru_location',
        on_delete=models.DO_NOTHING,
    )

    created_on = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        if MRULocation.objects.filter(client=self.client).count() >= MRU_COUNT:
            flag_delete = True
        else:
            flag_delete = False

        rst = None
        try:
            rst = super(MRULocation, self).save(*args, **kwargs)
        except IntegrityError:
            pass
        else:
            if flag_delete:
                MRULocation.objects.filter(client=self.client).order_by('-created_on').first().delete()

        return rst

    class Meta:
        app_label = 'mru_location'
        unique_together = (
            ('client', 'location'),
        )

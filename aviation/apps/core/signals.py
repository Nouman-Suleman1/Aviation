# signals.py


from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from aviation.apps.track.models import TrackedObject

# Save signal receivers for Aircraft TrackedObjects.

# We use the pre-save signal to determine if the owner has changed
# Receiving the post-save signal confirms that the save() method
# completed successfully on the instance and we update relevant
# invoices at that point

@receiver(pre_save, sender=TrackedObject)
def aircraft_pre_save(sender, **kwargs):
    "Pre-save handler for TrackedObjects that looks for aircraft"
    instance = kwargs['instance']
    if instance.pk and instance.category.slug == 'aircraft':
        orig = sender.objects.get(pk=instance.pk)
        if orig.owner != instance.owner:
            instance._owner_has_changed = True


@receiver(post_save, sender=TrackedObject)
def aircraft_post_save(sender, **kwargs):
    "Post-save handler for aircraft tracked objects"
    from aviation.apps.invoices import utils as invoice_utils

    instance = kwargs['instance']
    if getattr(instance, '_owner_has_changed', False):
        invoice_utils.aircraft_owner_changed(instance)

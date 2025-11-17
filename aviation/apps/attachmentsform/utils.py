from django.contrib.contenttypes.models import ContentType

from aviation.apps.attachmentsform import models


def attach_attachments_list(objects):
    """
    Attach all attachments to a list of model instances in a more efficient
    manor.
    """
    object_pks = {}
    for obj in objects:
        pks = object_pks.setdefault(type(obj), [])
        pks.append(obj.pk)

    ct_map = ContentType.objects.get_for_models(*list(object_pks.keys()))
    attachments = {}

    for model_class, pks in object_pks.items():
        attachments_map = {}
        qs = models.Attachment.objects.filter(
            content_type=ct_map[model_class], object_id__in=pks)
        for attachment in qs:
            obj_attachments = attachments_map.setdefault(
                attachment.object_id, [])
            obj_attachments.append(attachment)
        attachments[model_class] = attachments_map

    for obj in objects:
        attachments_map = attachments[type(obj)]
        obj.attachments_list = attachments_map.get(obj.pk) or []

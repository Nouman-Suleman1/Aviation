from django.contrib.contenttypes.models import ContentType

from aviation.apps.attachmentsform.models import Attachment


class AttachmentsFilterMixin(object):
    """
    Base mixin class for search and filter views.
    """

    def filter_attachments(self, queryset, attachments=True):
        # FUTURE: after Django 1.6, the commented code could be used rather
        # than a more taxing subquery.

        # queryset = queryset.annotate(attachment_count=Count('attachments'))
        # if receipt_status == 'has':
        #     queryset = queryset.filter(attachment_count__gt=0)
        # elif receipt_status == 'missing':
        #     queryset = queryset.filter(attachment_count=0)
        # return queryset

        ct = ContentType.objects.get_for_model(queryset.model)
        related_queryset = (
            Attachment.objects.filter(content_type=ct).values('object_id')
        )

        queryset = queryset.exclude(no_receipt=True)
        if attachments:
            method = queryset.filter
        else:
            method = queryset.exclude
        return method(pk__in=related_queryset)

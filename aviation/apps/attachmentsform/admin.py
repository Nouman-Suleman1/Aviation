from django.contrib import admin
from django.contrib.contenttypes.admin import GenericStackedInline
from aviation.apps.attachmentsform.models import Attachment


class AttachmentInlines(GenericStackedInline):
    model = Attachment
    extra = 1


class AttachmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'content_type',
        'object_id', 'attached_to', 'filename')
    verbose_name = 'Attachment'
    verbose_name_plural = 'Attachments'

    def filename(self, obj):
        return obj.attachment_file

admin.site.register(Attachment, AttachmentAdmin)

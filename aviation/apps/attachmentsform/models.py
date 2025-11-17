# Attachments models.
import datetime
import os
import shutil

from mimetypes import guess_type

from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

# pylint: disable=E1102
from aviation.apps.account.utils import get_obj_client


class AttachmentManager(models.Manager):

    def attachments_for_object(self, obj):
        object_type = ContentType.objects.get_for_model(obj)
        return self.filter(content_type__pk=object_type.id,
                           object_id=obj.id)


def attachment_upload_path(instance, filename):
    """
    Returns the new filename for uploaded attachments.
    Stores the attachment in a "per module/appname/primary key" folder.
    """
    rel = instance.attached_to

    # check to see if the instance is a placeholder and if so append
    # a date string to the filename.  If we don't do this check the filename
    # will be appended twice.
    if rel._meta.object_name.lower() == 'placeholder':
        datestring = datetime.datetime.now().strftime("%y%m%d%H%M%S")
        name, ext = os.path.splitext(filename)
        filename = '%s_%s%s' % (name, datestring, ext)

    if hasattr(rel, 'attachment_upload_to'):
        return rel.attachment_upload_to(filename)
    return 'attachments/%s_%s/%s/%s' % (
        rel._meta.app_label, rel._meta.object_name.lower(), rel.pk, filename)


class Placeholder(models.Model):
    class Meta:
        app_label = 'attachmentsform'

    key = models.CharField(_('key'), max_length=32, db_index=True)
    date_created = models.DateTimeField(
        _('date created'), default=timezone.now)


class Attachment(models.Model):
    class Meta:
        app_label = 'attachmentsform'

    objects = AttachmentManager()

    content_type = models.ForeignKey(ContentType, related_name='attachments', on_delete=models.PROTECT)
    object_id = models.PositiveIntegerField()
    attached_to = GenericForeignKey('content_type', 'object_id')
    uploaded_by = models.ForeignKey(
        User, blank=True, null=True, related_name="uploaded_attachments",
        verbose_name=_('uploaded by'), on_delete=models.PROTECT)
    attachment_file = models.FileField(
        _('attachment'), upload_to=attachment_upload_path, max_length=255)
    date_uploaded = models.DateTimeField(
        _('date uploaded'), default=timezone.now)

    class Meta:
        ordering = ['-date_uploaded']

    def __unicode__(self):
        """
        Return the filename as the unicode representation.
        """
        return self.filename

    def __str__(self):
        """
        Return the filename as the unicode representation.
        """
        return self.filename

    @property
    def placeholder(self):
        """
        If attached to a placeholder, return that object (otherwise return
        ``None``).
        """
        if isinstance(self.attached_to, Placeholder):
            return self.attached_to

    @property
    def filename(self):
        """
        Return the attachment filename (with no path).
        """
        return os.path.basename(self.attachment_file.name)

    @property
    def mimetype(self):
        return guess_type(self.filename)[0]

    def filetype(self, default='default'):
        if not self.mimetype:
            return default
        type_parts = self.mimetype.split('/', 1)
        filetype = type_parts[0]
        if filetype == 'application':
            filetype = type_parts[1]
            if filetype.startswith('x-'):
                filetype = filetype[2:]
            elif '.' in filetype:
                filetype = filetype[filetype.find('.') + 1:]
        return filetype or default

    def replace_attached_to(self, attached_to):
        """
        Replace the attached to source, moving the file to the correct
        location.
        """
        if self.attached_to == attached_to:
            return
        self.attached_to = attached_to
        storage = self.attachment_file.storage
        new_name = attachment_upload_path(self, self.filename)
        try:
            self.attachment_file.path
        except NotImplementedError:
            # We need a copy of the file so we can delete it after saving the
            # new one.
            original_file = self.attachment_file
            self.attachment_file = self.attachment_file.name
            # Some backends (s3boto) change the file name, so we need to
            # initiate a read of the source file before this happens.
            self.attachment_file.tell()
            new_name = storage.save(new_name, self.attachment_file)
            original_file.delete()
        else:
            new_dir = os.path.dirname(storage.path(new_name))
            if not os.path.exists(new_dir):
                os.makedirs(new_dir)
            new_name = storage.get_available_name(new_name)
            shutil.move(self.attachment_file.path, storage.path(new_name))
        self.attachment_file = new_name
        self.save()

    replace_attached_to.alters_data = True

    def get_permission_client(self, *args, **kwargs):
        return get_obj_client(self.attached_to, *args, **kwargs)

    def grant_permissions(self, *args, **kwargs):
        obj_func = getattr(self.attached_to, 'grant_permissions', None)
        if obj_func:
            return obj_func(*args, **kwargs)
        return []

    def revoke_permissions(self, *args, **kwargs):
        obj_func = getattr(self.attached_to, 'revoke_permissions', None)
        if obj_func:
            return obj_func(*args, **kwargs)
        return []

    def serialize(self):
        """
        Returns JSON representation of Attachment for API's needs.
        """
        return {
            "id": self.id,
            "filename": self.filename,
            "url": self.attachment_file.url
        }

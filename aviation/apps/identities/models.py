from django.contrib.auth.models import User
from django.db import models
from easy_thumbnails.fields import ThumbnailerImageField

from aviation.apps.core.models import ProfileBase


def avatar_upload_path(instance, filename):
    return 'avatars/%s/%s' % (instance.user.username, filename)


class Identity(ProfileBase):
    class Meta:
        app_label = 'identities'

    user = models.OneToOneField(User, related_name='identity', on_delete=models.PROTECT)
    avatar = ThumbnailerImageField(
        upload_to=avatar_upload_path, blank=True, null=True,
        resize_source={'size': (600, 600)})

    # Let the sandbox know that we shouldn't duplicate this object.
    _sandbox_nocopy = True

    def __unicode__(self):
        return 'Identity for %s' % self.user.email

    def __str__(self):
        return 'Identity for %s' % self.user.email

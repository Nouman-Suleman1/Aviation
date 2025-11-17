from django.db import models
from django.contrib.auth.models import User
from django.conf import settings

from sorl.thumbnail import ImageField


class Thumbnail(models.Model):
    image = ImageField(upload_to='thumbnails/%Y/%m/%d/')

    class Meta:
        app_label = 'thumbnails'

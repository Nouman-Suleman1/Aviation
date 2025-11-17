# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import timezone_field.fields
import easy_thumbnails.fields
from django.conf import settings
import aviation.apps.identities.models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Identity',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('phone', models.CharField(max_length=100, null=True, blank=True)),
                ('timezone', timezone_field.fields.TimeZoneField(null=True, blank=True, default=None)),
                ('avatar', easy_thumbnails.fields.ThumbnailerImageField(null=True, upload_to=aviation.apps.identities.models.avatar_upload_path, blank=True)),
                ('user', models.OneToOneField(related_name='identity', to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]

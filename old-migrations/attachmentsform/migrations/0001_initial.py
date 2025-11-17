# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import django.utils.timezone
import aviation.apps.attachmentsform.models
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('contenttypes', '0002_remove_content_type_name'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Attachment',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('object_id', models.PositiveIntegerField()),
                ('attachment_file', models.FileField(verbose_name='attachment', max_length=255, upload_to=aviation.apps.attachmentsform.models.attachment_upload_path)),
                ('date_uploaded', models.DateTimeField(verbose_name='date uploaded', default=django.utils.timezone.now)),
                ('content_type', models.ForeignKey(related_name='attachments', to='contenttypes.ContentType')),
                ('uploaded_by', models.ForeignKey(verbose_name='uploaded by', related_name='uploaded_attachments', blank=True, null=True, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-date_uploaded'],
            },
        ),
        migrations.CreateModel(
            name='Placeholder',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('key', models.CharField(verbose_name='key', max_length=32, db_index=True)),
                ('date_created', models.DateTimeField(verbose_name='date created', default=django.utils.timezone.now)),
            ],
        ),
    ]

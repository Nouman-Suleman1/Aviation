# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0001_initial'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]

    operations = [
        migrations.CreateModel(
            name='Discussion',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('path', models.CharField(max_length=255, unique=True)),
                ('depth', models.PositiveIntegerField()),
                ('numchild', models.PositiveIntegerField(default=0)),
                ('date_submitted', models.DateTimeField(default=django.utils.timezone.now)),
                ('comment', models.TextField(verbose_name='Comment')),
                ('object_id', models.PositiveIntegerField()),
                ('date_due', models.DateField(null=True, blank=True)),
                ('date_completed', models.DateTimeField(null=True, blank=True)),
                ('system_comment', models.IntegerField(null=True, blank=True)),
                ('completed_by', models.ForeignKey(related_name='completed_discussions', blank=True, null=True, to='account.ClientProfile')),
                ('content_type', models.ForeignKey(related_name='discussions', to='contenttypes.ContentType')),
                ('profile', models.ForeignKey(related_name='created_discussions', to='account.ClientProfile')),
            ],
            options={
                'ordering': ('path',),
            },
        ),
        migrations.CreateModel(
            name='Mention',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('date_cleared', models.DateTimeField(null=True, blank=True)),
                ('discussion', models.ForeignKey(related_name='mentions', to='discussions.Discussion')),
                ('profile', models.ForeignKey(to='account.ClientProfile')),
            ],
        ),
    ]

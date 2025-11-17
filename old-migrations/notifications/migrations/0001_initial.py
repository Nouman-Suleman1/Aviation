# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Message',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('text', models.TextField()),
                ('read', models.BooleanField(default=False)),
                ('important', models.BooleanField(default=False)),
                ('date_sent', models.DateTimeField(null=True, blank=True)),
                ('date_created', models.DateTimeField(default=django.utils.timezone.now)),
                ('url', models.CharField(max_length=255)),
                ('profile', models.ForeignKey(to='account.ClientProfile')),
            ],
            options={
                'ordering': ('-date_created',),
            },
        ),
    ]

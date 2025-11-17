# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0002_auto_20180829_1337'),
        ('services', '0001_initial'),
        ('identities', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Subscription',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('date_created', models.DateTimeField(verbose_name='date created', default=django.utils.timezone.now)),
                ('active', models.BooleanField(verbose_name='active', default=True)),
                ('client', models.OneToOneField(to='account.Client')),
                ('created_by', models.ForeignKey(to='identities.Identity')),
                ('level', models.ForeignKey(to='services.ServiceLevel')),
            ],
        ),
    ]

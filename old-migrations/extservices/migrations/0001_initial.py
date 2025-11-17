# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import django.utils.timezone
from jsonfield import JSONField

class Migration(migrations.Migration):

    dependencies = [
        ('account', '0002_auto_20180829_1337'),
        ('financial', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='ServiceAccount',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('financial_account_number', models.CharField(max_length=200, null=True, blank=True)),
                ('service_account_identifier', models.CharField(max_length=200, null=True, blank=True)),
                ('service_account_number', models.CharField(max_length=200, null=True, blank=True)),
                ('active', models.BooleanField(verbose_name='active', default=True)),
                ('date_created', models.DateTimeField(default=django.utils.timezone.now)),
                ('date_updated', models.DateTimeField(null=True, blank=True)),
                ('metadata', JSONField(null=True, blank=True)),
                ('account', models.ForeignKey(related_name='account_profile', blank=True, null=True, to='financial.Account')),
                ('profile', models.ForeignKey(blank=True, null=True, to='account.ClientProfile')),
            ],
        ),
        migrations.CreateModel(
            name='ServiceCredential',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('username', models.CharField(verbose_name='Username', max_length=200)),
                ('password', models.CharField(verbose_name='Password', max_length=200)),
                ('service', models.CharField(verbose_name='Service', max_length=30, null=True, choices=[('yodlee', 'Yodlee')], blank=True)),
                ('profile', models.ForeignKey(to='account.ClientProfile')),
            ],
        ),
    ]

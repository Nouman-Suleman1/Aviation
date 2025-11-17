# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import aviation.apps.account.models
import django.utils.timezone
import timezone_field.fields
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AuthToken',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('token', models.CharField(verbose_name='Token', max_length=22, db_index=True, unique=True)),
            ],
            options={
                'db_table': 'client_authtoken',
            },
        ),
        migrations.CreateModel(
            name='Client',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('name', models.CharField(verbose_name='Name', max_length=100)),
                ('slug', models.SlugField(verbose_name='Slug', max_length=30, unique=True)),
                ('date_created', models.DateTimeField(verbose_name='Date Joined', default=django.utils.timezone.now)),
                ('status', models.CharField(verbose_name='Status', max_length=1, choices=[('T', 'Trial'), ('A', 'Active'), ('L', 'Lockdown'), ('R', 'Inactive')], default='T')),
                ('logo', models.FileField(verbose_name='Logo', null=True, upload_to=aviation.apps.account.models.logo_upload_path, blank=True)),
                ('sandbox_template', models.BooleanField(verbose_name='Sandbox Template', default=False)),
                ('description', models.TextField(verbose_name='description', null=True, blank=True)),
                ('visibility', models.IntegerField(verbose_name='visibility', choices=[(0, 'Public'), (1, 'Semi-Public'), (2, 'Private')], default=2)),
            ],
            options={
                'db_table': 'client_client',
                'ordering': ('name',),
            },
        ),
        migrations.CreateModel(
            name='ClientProfile',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('phone', models.CharField(max_length=100, null=True, blank=True)),
                ('timezone', timezone_field.fields.TimeZoneField(null=True, blank=True, default=None)),
                ('_permissions', models.TextField(blank=True)),
                ('active', models.BooleanField(verbose_name='Active', help_text='Inactive users cannot sign in or collaborate.', default=True)),
                ('receive_system_comments', models.BooleanField(verbose_name='Receive System Comments', default=False)),
                ('executive_reviewer', models.BooleanField(verbose_name='Executive reviewer', default=False)),
                ('use_identity_fields', models.BooleanField(verbose_name='Use Identity Fields', default=False)),
                ('first_name', models.CharField(verbose_name='first name', max_length=30, null=True, blank=True)),
                ('last_name', models.CharField(verbose_name='last name', max_length=30, null=True, blank=True)),
                ('email', models.EmailField(verbose_name='Email address', max_length=100, null=True, blank=True)),
                ('avatar', models.ImageField(verbose_name='Photo', null=True, upload_to=aviation.apps.account.models.avatar_upload_path, blank=True)),
                ('client', models.ForeignKey(related_name='profiles', to='account.Client')),
                ('user', models.ForeignKey(blank=True, null=True, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'client_clientprofile',
            },
        ),
        migrations.CreateModel(
            name='ClientProfileRate',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('rate', models.DecimalField(verbose_name='Rate', null=True, decimal_places=2, blank=True, help_text='Rate per hour', max_digits=6)),
                ('client_profile', models.OneToOneField(to='account.ClientProfile')),
            ],
            options={
                'db_table': 'client_clientprofilerate',
            },
        ),
        migrations.CreateModel(
            name='ProfileClaim',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('sent', models.DateTimeField(verbose_name='Sent', default=django.utils.timezone.now)),
                ('hash', models.CharField(verbose_name='Hash', max_length=20)),
                ('invited_by', models.ForeignKey(related_name='invited_by', blank=True, null=True, to='account.ClientProfile')),
                ('profile', models.OneToOneField(to='account.ClientProfile')),
            ],
            options={
                'db_table': 'client_profileclaim',
            },
        ),
    ]

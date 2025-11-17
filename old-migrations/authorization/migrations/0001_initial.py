# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='OAuthClient',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('name', models.CharField(max_length=255)),
                ('client_id', models.CharField(max_length=255)),
                ('client_secret', models.CharField(max_length=255)),
                ('redirect_uri', models.CharField(max_length=255, help_text='URI to return user to your application.')),
                ('active', models.BooleanField(default=True)),
            ],
            options={
                'verbose_name': 'OAuth Client',
                'db_table': 'api_oauth_client',
                'verbose_name_plural': 'OAuth Clients',
            },
        ),
    ]

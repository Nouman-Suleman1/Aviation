# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0001_initial'),
        ('track', '0002_category_categorygroup_trackedobject'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='client',
            name='category_group',
            field=models.ForeignKey(to='track.CategoryGroup'),
        ),
        migrations.AddField(
            model_name='client',
            name='owner',
            field=models.ForeignKey(to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='authtoken',
            name='profile',
            field=models.OneToOneField(related_name='auth_token', to='account.ClientProfile'),
        ),
    ]

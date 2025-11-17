# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import datetime


class Migration(migrations.Migration):

    dependencies = [
        ('track', '0002_category_categorygroup_trackedobject'),
    ]

    operations = [
        migrations.AddField(
            model_name='trackedobject',
            name='last_modified',
            field=models.DateTimeField(auto_now=True, default=datetime.datetime(2019, 12, 18, 18, 55, 49, 77828)),
            preserve_default=False,
        ),
    ]

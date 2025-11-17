# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('track', '0002_category_categorygroup_trackedobject'),
    ]

    operations = [
        migrations.CreateModel(
            name='ServiceLevel',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('name', models.CharField(verbose_name='name', max_length=100, help_text='eg: Solo Flier')),
                ('active', models.BooleanField(verbose_name='active', default=True)),
                ('invoicing', models.IntegerField(verbose_name='invoicing', choices=[(0, 'No'), (1, 'Yes')], default=1)),
                ('multiple_companies', models.IntegerField(verbose_name='multiple_companies', choices=[(0, 'No'), (1, 'Yes')], default=1)),
                ('vertical', models.ForeignKey(to='track.CategoryGroup')),
            ],
            options={
                'ordering': ('id',),
            },
        ),
    ]

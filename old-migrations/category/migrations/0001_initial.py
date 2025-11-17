# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('financial', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='ExpenseIncomeCategory',
            fields=[
            ],
            options={
                'verbose_name': 'ExpenseIncomeCategory',
                'proxy': True,
                'verbose_name_plural': 'ExpenseIncomeCategories',
            },
            bases=('financial.account',),
        ),
    ]

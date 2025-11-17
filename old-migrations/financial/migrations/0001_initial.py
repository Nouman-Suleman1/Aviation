# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import django.core.validators
import aviation.apps.financial.validators


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0002_auto_20180829_1337'),
        ('enterprise', '0001_initial'),
        ('location', '0001_initial'),
        ('track', '0002_category_categorygroup_trackedobject'),
    ]

    operations = [
        migrations.CreateModel(
            name='Account',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('title', models.CharField(max_length=100)),
                ('account_type', models.CharField(max_length=1, db_index=True, choices=[('B', 'Bank'), ('R', 'Receivable'), ('O', 'Other Asset'), ('P', 'Payable'), ('C', 'Credit Card'), ('L', 'Other Liability'), ('Q', 'Equity'), ('I', 'Income'), ('E', 'Expense')])),
                ('active', models.BooleanField(default=True)),
                ('description', models.TextField(verbose_name='Description', blank=True)),
                ('categories', models.ManyToManyField(verbose_name='categories', related_name='accounts', to='track.Category', blank=True)),
                ('client', models.ForeignKey(related_name='accounts', to='account.Client')),
                ('company', models.ForeignKey(related_name='accounts', blank=True, null=True, to='enterprise.Company')),
                ('parent', models.ForeignKey(related_name='children', blank=True, null=True, to='financial.Account')),
            ],
            options={
                'ordering': ['title'],
            },
        ),
        migrations.CreateModel(
            name='LineItem',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('description', models.TextField(blank=True)),
                ('date', models.DateField(null=True, blank=True)),
                ('charge_rate', models.DecimalField(validators=[aviation.apps.financial.validators.not_zero, django.core.validators.MinValueValidator(0)], null=True, decimal_places=5, blank=True, max_digits=22)),
                ('charge_units', models.DecimalField(validators=[aviation.apps.financial.validators.not_zero, django.core.validators.MinValueValidator(0)], null=True, decimal_places=5, blank=True, default=1, max_digits=22)),
                ('amount', models.DecimalField(null=True, decimal_places=5, blank=True, max_digits=22)),
                ('account', models.ForeignKey(blank=True, null=True, to='financial.Account')),
                ('invoicee', models.ForeignKey(blank=True, null=True, to='enterprise.BillingInfo')),
                ('location', models.ForeignKey(blank=True, null=True, to='location.Location')),
                ('tracked_object', models.ForeignKey(blank=True, null=True, to='track.TrackedObject')),
            ],
        ),
        migrations.CreateModel(
            name='Transaction',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('assigned_deadline', models.DateField(null=True, blank=True)),
                ('amount', models.DecimalField(db_index=True, null=True, decimal_places=5, blank=True, max_digits=22)),
                ('transaction_type', models.CharField(max_length=1, db_index=True, choices=[('E', 'Expense'), ('C', 'Collection'), ('H', 'Invoice'), ('P', 'Remittance'), ('B', 'Bill'), ('T', 'Transfer'), ('I', 'Initial Balance')], default='E')),
                ('date_transacted', models.DateField(null=True, blank=True)),
                ('posted', models.BooleanField(default=False)),
                ('assigned', models.ForeignKey(related_name='financial_transaction_assigned', blank=True, null=True, to='account.ClientProfile')),
                ('collaborate_owner', models.ForeignKey(related_name='financial_transaction_owned', blank=True, null=True, to='account.ClientProfile')),
                ('collaborators', models.ManyToManyField(related_name='financial_transaction_shared', to='account.ClientProfile')),
            ],
            options={
                'ordering': ('-date_transacted',),
            },
        ),
        migrations.AddField(
            model_name='lineitem',
            name='transaction',
            field=models.ForeignKey(related_name='lineitems', to='financial.Transaction'),
        ),
    ]

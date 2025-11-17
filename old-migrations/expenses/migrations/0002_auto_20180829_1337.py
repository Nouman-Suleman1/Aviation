# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0002_auto_20180829_1337'),
        ('financial', '0001_initial'),
        ('expenses', '0001_add_memorized_fields'),
    ]

    operations = [
        migrations.CreateModel(
            name='Expense',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('assigned_deadline', models.DateField(null=True, blank=True)),
                ('payee', models.CharField(max_length=60, blank=True)),
                ('memo', models.TextField(blank=True)),
                ('check_number', models.CharField(max_length=30, blank=True)),
                ('external_id', models.CharField(max_length=200, null=True, blank=True, default='')),
                ('date_created', models.DateTimeField(default=django.utils.timezone.now)),
                ('date_submitted', models.DateTimeField(null=True, blank=True)),
                ('date_posted', models.DateTimeField(null=True, blank=True)),
                ('date_due', models.DateField(null=True, blank=True)),
                ('date_paid', models.DateField(null=True, blank=True)),
                ('reimburse', models.NullBooleanField(default=False)),
                ('no_receipt', models.NullBooleanField(default=False)),
                ('memorized', models.NullBooleanField(default=False)),
                ('memorized_name', models.CharField(max_length=60, null=True, blank=True)),
                ('assigned', models.ForeignKey(related_name='expenses_expense_assigned', blank=True, null=True, to='account.ClientProfile')),
                ('client', models.ForeignKey(related_name='expenses', to='account.Client')),
                ('collaborate_owner', models.ForeignKey(related_name='expenses_expense_owned', blank=True, null=True, to='account.ClientProfile')),
                ('collaborators', models.ManyToManyField(related_name='expenses_expense_shared', to='account.ClientProfile')),
                ('created_by', models.ForeignKey(related_name='expense_created_by_set', to='account.ClientProfile')),
                ('expensed_by', models.ForeignKey(related_name='expense_expensed_by_set', to='account.ClientProfile')),
                ('transaction', models.ForeignKey(related_name='transaction_expense', to='financial.Transaction')),
            ],
            options={
                'ordering': ('-transaction__date_transacted',),
            },
        ),
        migrations.CreateModel(
            name='Payee',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('name', models.CharField(verbose_name='Name', max_length=100)),
                ('client', models.ForeignKey(related_name='payees', to='account.Client')),
            ],
            options={
                'ordering': ('name',),
            },
        ),
        migrations.CreateModel(
            name='Payment',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('check_number', models.CharField(max_length=30, blank=True)),
                ('entered_by', models.ForeignKey(related_name='payment_entered_by_set', blank=True, null=True, to='account.ClientProfile')),
                ('expense', models.ForeignKey(related_name='payments', blank=True, null=True, to='expenses.Expense')),
                ('transaction', models.OneToOneField(to='financial.Transaction')),
            ],
        ),
        migrations.AlterUniqueTogether(
            name='expense',
            unique_together=set([('id', 'external_id')]),
        ),
    ]

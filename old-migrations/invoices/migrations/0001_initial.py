# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0002_auto_20180829_1337'),
        ('enterprise', '0001_initial'),
        ('track', '0002_category_categorygroup_trackedobject'),
        ('financial', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Collection',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('notes', models.TextField(blank=True)),
                ('received_from', models.CharField(max_length=60, blank=True)),
                ('entered_by', models.ForeignKey(related_name='collection_entered_by_set', blank=True, null=True, to='account.ClientProfile')),
            ],
        ),
        migrations.CreateModel(
            name='ExpenseCharge',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('charge', models.ForeignKey(related_name='expensecharges', to='financial.LineItem')),
                ('expense', models.ForeignKey(related_name='invoice_charge', to='financial.LineItem')),
            ],
        ),
        migrations.CreateModel(
            name='Invoice',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('assigned_deadline', models.DateField(null=True, blank=True)),
                ('payment_terms', models.IntegerField(verbose_name='payment terms', choices=[(0, 'Upon receipt'), (1, 'Net 15'), (2, 'Net 30'), (3, 'Net 45'), (4, 'Net 60'), (5, 'Select date')], default=0)),
                ('billing_email', models.EmailField(verbose_name='billing email', max_length=150, blank=True)),
                ('billing_cc_email', models.EmailField(verbose_name='billing CC email', max_length=150, blank=True)),
                ('billing_address', models.TextField(verbose_name='billing address', blank=True)),
                ('remittance_email', models.EmailField(verbose_name='remittance email', max_length=150, blank=True)),
                ('remittance_address', models.TextField(verbose_name='remittance', blank=True)),
                ('remittance_instructions', models.TextField(verbose_name='instructions', blank=True)),
                ('signature', models.TextField(verbose_name='signature', blank=True)),
                ('number', models.PositiveIntegerField(verbose_name='number')),
                ('from_name', models.CharField(max_length=100, blank=True)),
                ('to_name', models.CharField(max_length=100, blank=True)),
                ('date_send', models.DateField(verbose_name='date send', null=True, blank=True)),
                ('description', models.TextField(verbose_name='description', blank=True)),
                ('view_key', models.CharField(verbose_name='view key', max_length=36, null=True, unique=True, blank=True)),
                ('date_due', models.DateField(null=True, blank=True)),
                ('date_created', models.DateTimeField(default=django.utils.timezone.now)),
                ('assigned', models.ForeignKey(related_name='invoices_invoice_assigned', blank=True, null=True, to='account.ClientProfile')),
                ('billing_from', models.ForeignKey(related_name='billing_from', blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='enterprise.BillingInfo')),
                ('billing_to', models.ForeignKey(related_name='billing_to', blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='enterprise.BillingInfo')),
                ('client', models.ForeignKey(related_name='invoices', to='account.Client')),
                ('collaborate_owner', models.ForeignKey(related_name='invoices_invoice_owned', blank=True, null=True, to='account.ClientProfile')),
                ('collaborators', models.ManyToManyField(related_name='invoices_invoice_shared', to='account.ClientProfile')),
                ('transaction', models.ForeignKey(related_name='transaction_invoice', blank=True, null=True, to='financial.Transaction')),
                ('void', models.ForeignKey(related_name='void_invoice_transaction', blank=True, null=True, to='financial.Transaction')),
            ],
        ),
        migrations.CreateModel(
            name='UsageCharge',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('charge', models.ForeignKey(related_name='usagecharges', to='financial.LineItem')),
                ('source', models.ForeignKey(related_name='invoice_charge', to='track.TrackedObject')),
            ],
        ),
        migrations.AddField(
            model_name='collection',
            name='invoice',
            field=models.ForeignKey(related_name='collections', to='invoices.Invoice'),
        ),
        migrations.AddField(
            model_name='collection',
            name='transaction',
            field=models.OneToOneField(to='financial.Transaction'),
        ),
        migrations.AlterUniqueTogether(
            name='invoice',
            unique_together=set([('client', 'number')]),
        ),
    ]

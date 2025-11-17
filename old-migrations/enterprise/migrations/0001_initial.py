# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0001_initial'),
        ('contenttypes', '0002_remove_content_type_name'),
    ]

    operations = [
        migrations.CreateModel(
            name='BillingInfo',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('payment_terms', models.IntegerField(verbose_name='payment terms', choices=[(0, 'Upon receipt'), (1, 'Net 15'), (2, 'Net 30'), (3, 'Net 45'), (4, 'Net 60'), (5, 'Select date')], default=0)),
                ('billing_email', models.EmailField(verbose_name='billing email', max_length=150, blank=True)),
                ('billing_cc_email', models.EmailField(verbose_name='billing CC email', max_length=150, blank=True)),
                ('billing_address', models.TextField(verbose_name='billing address', blank=True)),
                ('remittance_email', models.EmailField(verbose_name='remittance email', max_length=150, blank=True)),
                ('remittance_address', models.TextField(verbose_name='remittance', blank=True)),
                ('remittance_instructions', models.TextField(verbose_name='instructions', blank=True)),
                ('signature', models.TextField(verbose_name='signature', blank=True)),
                ('name', models.CharField(max_length=100)),
                ('object_id', models.PositiveIntegerField(null=True)),
                ('is_company', models.BooleanField(verbose_name='is company', default=False)),
                ('client', models.ForeignKey(to='account.Client')),
                ('content_type', models.ForeignKey(related_name='billing_info', null=True, to='contenttypes.ContentType')),
            ],
            options={
                'db_table': 'invoices_billinginfo',
                'ordering': ('name',),
            },
        ),
        migrations.CreateModel(
            name='Company',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('name', models.CharField(verbose_name='Name', max_length=100)),
                ('active', models.BooleanField(verbose_name='Active', default=True)),
                ('client', models.ForeignKey(related_name='companies', to='account.Client')),
            ],
            options={
                'db_table': 'client_company',
                'verbose_name_plural': 'companies',
            },
        ),
    ]

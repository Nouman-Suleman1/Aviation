# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('account', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Country',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('code', models.CharField(verbose_name='Code', max_length=10, db_index=True, unique=True)),
                ('name', models.CharField(verbose_name='Name', max_length=255, db_index=True, unique=True)),
            ],
        ),
        migrations.CreateModel(
            name='Location',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('name', models.CharField(verbose_name='Name', max_length=255, db_index=True)),
                ('gps', models.CharField(verbose_name='GPS coordinates', max_length=100, null=True, blank=True)),
                ('main_code', models.CharField(verbose_name='Main code', max_length=100, db_index=True)),
                ('other_codes', models.CharField(verbose_name='Other codes', max_length=255, null=True, blank=True)),
                ('tooltip', models.TextField(blank=True)),
                ('location_type', models.SmallIntegerField(verbose_name='Location type', choices=[(1, 'Municipality'), (2, 'Airport'), (3, 'Seaport'), (4, 'Railroad station'), (5, 'Heliport'), (6, 'Closed'), (100, 'Unspecified location type')], db_index=True)),
                ('source', models.SmallIntegerField(verbose_name='Source', choices=[(1, 'Custom entry'), (2, 'ourairports.com')], db_index=True)),
                ('search_field', models.TextField(verbose_name='Search field', db_index=True)),
                ('client', models.ForeignKey(blank=True, null=True, to='account.Client')),
                ('municipality', models.ForeignKey(related_name='sublocations', blank=True, null=True, to='location.Location')),
            ],
        ),
        migrations.CreateModel(
            name='Region',
            fields=[
                ('id', models.AutoField(serialize=False, auto_created=True, verbose_name='ID', primary_key=True)),
                ('code', models.CharField(verbose_name='Code', max_length=10, db_index=True, unique=True)),
                ('local_code', models.CharField(verbose_name='Local code', max_length=10, db_index=True)),
                ('name', models.CharField(verbose_name='Name', max_length=255, db_index=True)),
                ('continent', models.CharField(verbose_name='Continent', max_length=5, db_index=True)),
                ('country', models.ForeignKey(to='location.Country')),
            ],
        ),
        migrations.AddField(
            model_name='location',
            name='region',
            field=models.ForeignKey(blank=True, null=True, to='location.Region'),
        ),
    ]

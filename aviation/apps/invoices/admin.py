#!/usr/bin/env python
from django.contrib import admin
from aviation.apps.invoices.models import Invoice
from aviation.apps.enterprise.models import BillingInfo


class BillingInfoAdmin(admin.ModelAdmin):
    model = BillingInfo
    list_display = ('id', 'name',
        'client', 'object_id', 'billing_object', 'is_company')

admin.site.register(BillingInfo, BillingInfoAdmin)
admin.site.register(Invoice)

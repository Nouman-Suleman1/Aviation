#!/usr/bin/env python

from django.contrib import admin
from aviation.apps.mru_location.models import MRULocation


class MRULocationAdmin(admin.ModelAdmin):
    model = MRULocation
    list_display = ('id', 'client', 'location', 'created_on')


admin.site.register(MRULocation, MRULocationAdmin)

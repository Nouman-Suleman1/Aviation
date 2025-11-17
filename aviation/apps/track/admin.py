#!/usr/bin/env python
from django.contrib import admin
from aviation.apps.core.utils import info
import aviation.apps.track.models as track


class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    fieldsets = (
        (None, {
            'fields': (
                ('name', 'slug'),
                'top_category',
                'associated_categories',
            )
        }),
        ('Optional category attributes', {
            'fields': (
                ('date_purchased', 'purchase_price'),
                ('date_sold', 'sale_price'),
                'location',
                ('start_date', 'end_date'),
                ('start_location', 'end_location'),
                'description',
                'rank',
                ('make', 'model', 'fuel_capacity', 'carrying_capacity'),
                ('serial_number', 'tail_number'),
                ('pilots', 'passengers'),
                ('engine_hours', 'fuel_burned', 'distance', 'rate'),
            )
        })
    )

admin.site.register(track.Category, CategoryAdmin)
admin.site.register(track.CategoryGroup)


class TrackedObjectAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'client', 'category')
    list_filter = ('client', 'title', 'category',)
    search_fields = ['id', 'title', 'category']

    def title(obj):
        return str(info(obj))

admin.site.register(track.TrackedObject, TrackedObjectAdmin)

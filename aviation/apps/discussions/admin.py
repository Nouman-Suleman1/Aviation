#!/usr/bin/env python
from django.contrib import admin
from aviation.apps.discussions.models import Discussion


class DiscussionAdmin(admin.ModelAdmin):
    list_display = ('id', 'comment',
        'attached_to', 'profile', 'date_submitted')

    def attached_to(self, obj):
        obj_type = obj.object_type_for_object(obj.attached_to)
        return '%s (%s)' % (obj_type, obj.object_id)

admin.site.register(Discussion, DiscussionAdmin)

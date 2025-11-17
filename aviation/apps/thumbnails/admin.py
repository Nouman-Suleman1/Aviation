from django.contrib import admin

from .models import Thumbnail


class ThumbnailAdmin(admin.ModelAdmin):
    model = Thumbnail
    list_display = ('image',)


admin.site.register(Thumbnail, ThumbnailAdmin)

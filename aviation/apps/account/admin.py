from django.contrib import admin

from aviation.apps.account import models


class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ('__unicode__', 'client', 'timezone_to_use')
    list_filter = ('client',)

    def timezone_to_use(self, instance):
        return instance.timezone


class ClientAdmin(admin.ModelAdmin):
    list_display = ('__unicode__', 'slug', 'owner_email')

    def owner_email(self, instance):
        return instance.owner.email


admin.site.register(models.ClientProfile, ClientProfileAdmin)
admin.site.register(models.Client, ClientAdmin)
admin.site.register(models.ProfileClaim)

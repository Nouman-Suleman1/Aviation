import aviation.apps.authorization.models as authorization
from django.contrib import admin


class OAuthClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'client_id', 'client_secret', 'redirect_uri', 'active',)
    list_filter = ('name', 'active')

admin.site.register(authorization.OAuthClient, OAuthClientAdmin)

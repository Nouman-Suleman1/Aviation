from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from aviation.apps.identities.models import Identity
from django.contrib.auth.models import User

class IdentityInline(admin.StackedInline):
    model = Identity

class IdentityUserAdmin(UserAdmin):
    inlines = [IdentityInline]

admin.site.unregister(User)
admin.site.register(User, IdentityUserAdmin)

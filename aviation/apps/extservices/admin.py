from django.contrib import admin

from aviation.apps.extservices import models as service_models

admin.site.register(service_models.ServiceCredential)
admin.site.register(service_models.ServiceAccount)

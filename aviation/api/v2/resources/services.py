

from rest_framework import viewsets

from ..serializers import services as service_serializers
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.services import models as service_models


class ServiceLevels(APILoggingMixin,
                    viewsets.ReadOnlyModelViewSet):
    """
    Endpoint to display service levels
    """
    model = service_models.ServiceLevel
    serializer_class = service_serializers.ServiceLevelSerializer

    def get_queryset(self, **kwargs):
        return self.model.objects.active()

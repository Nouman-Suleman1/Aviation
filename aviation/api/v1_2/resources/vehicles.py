from rest_framework import (
    mixins,
    viewsets,
)

from ..serializers import vehicles
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.track import models as track_models


class Aircraft(APILoggingMixin,
               mixins.ListModelMixin,
               viewsets.GenericViewSet):
    """
    Aircraft endpoints.
    """
    model = track_models.TrackedObject
    permission_classes = (AwarnysClientPermissions, )
    serializer_class = vehicles.AircraftSerializer

    def get_queryset(self):
        aircraft = self.model.objects\
            .for_client(self.request.awarnys_client)\
            .filter(category__slug='aircraft')\
            .order_by('tail_number', 'model')
        if not self.include_inactive:
            aircraft = aircraft.active()

        return aircraft

    def list(self, request, *args, **kwargs):
        """
        List active aircraft.

        include_inactive -- adds inactive aircraft to the list (optional).
        """
        self.include_inactive = 'include_inactive' in self.request.GET
        return super(Aircraft, self).list(request, *args, **kwargs)

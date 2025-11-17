from rest_framework import (
    mixins,
    viewsets,
)

from ..serializers import overhead
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.track import models as track_models


class Overhead(APILoggingMixin,
               mixins.ListModelMixin,
               viewsets.GenericViewSet):
    """
    Overhead endpoints.
    """
    model = track_models.TrackedObject
    permission_classes = (AwarnysClientPermissions, )
    serializer_class = overhead.OverheadSerializer

    def get_queryset(self):
        overhead = self.model.objects\
            .for_client(self.request.awarnys_client)\
            .filter(category__slug='overhead')
        if not self.include_inactive:
            overhead = overhead.active()

        return overhead

    def list(self, request, *args, **kwargs):
        """
        List active overhead.

        include_inactive -- adds inactive overhead to the list (optional).
        """
        self.include_inactive = 'include_inactive' in self.request.GET
        return super(Overhead, self).list(request, *args, **kwargs)

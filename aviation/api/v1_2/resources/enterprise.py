

from rest_framework import (
    mixins,
    viewsets,
)

from aviation.api.core import Paginate
from ..serializers import enterprise
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.account import views as core_views
from aviation.apps.enterprise import models as enterprise_models


class Company(APILoggingMixin,
              viewsets.GenericViewSet,
              mixins.ListModelMixin,
              core_views.ObjPermissionMixin):
    """
    Company list endpoint
    """
    model = enterprise_models.Company
    permission_classes = (AwarnysClientPermissions, )
    serializer_class = enterprise.CompanySerializer

    def get_queryset(self):
        return (enterprise_models.Company.objects.filter(
            client__slug=self.request.awarnys_client.slug))

    def list(self, request, *args, **kwargs):
        """
        Return all company info records for the current client
        """
        return super(Company, self).list(request, *args, **kwargs)


class BillingInfo(APILoggingMixin,
                  mixins.CreateModelMixin,
                  mixins.ListModelMixin,
                  mixins.RetrieveModelMixin,
                  mixins.UpdateModelMixin,
                  viewsets.GenericViewSet,
                  Paginate,
                  ):
    """
    All BillingInfo-related API endpoints.
    """
    model = enterprise_models.BillingInfo
    permission_classes = (AwarnysClientPermissions, )
    serializer_class = enterprise.BillingInfoSerializer

    def get_queryset(self):
        return (enterprise_models.BillingInfo.objects
                .active_for_client(self.request.awarnys_client)
                )

    def list(self, request, *args, **kwargs):
        """
        Return all billing info records.
        """
        return super(BillingInfo, self).list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        """
        Create billing info record.
        """
        return super(BillingInfo, self).create(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        """
        Return single billing info record.
        """
        return super(BillingInfo, self).retrieve(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        """
        Update billing info record.
        """
        return super(BillingInfo, self)\
            .partial_update(request, *args, **kwargs)

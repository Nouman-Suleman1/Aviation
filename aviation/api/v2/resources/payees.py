
from rest_framework import (
    mixins,
    permissions,
    viewsets,
)
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.api.v2.serializers import payees
from aviation.apps.expenses.models import Payee


class Payees(APILoggingMixin,
                     mixins.ListModelMixin,
                     viewsets.GenericViewSet):
    """
    List active payees.
    """
    model = Payee
    permission_classes = (permissions.IsAuthenticated, )
    serializer_class = payees.PayeeSerializer

    def get_queryset(self):
        payees = Payee.objects.filter(
            client=self.request.awarnys_client)
        return payees
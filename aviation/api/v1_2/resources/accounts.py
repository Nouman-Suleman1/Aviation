from rest_framework import (
    mixins,
    viewsets,
)
from rest_framework.response import Response

from ..serializers import categories
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.account import views as core_views
from aviation.apps.financial import (
    models as financial_models,
    utils as financial_utils,
)


class Accounts(APILoggingMixin,
               viewsets.GenericViewSet,
               mixins.ListModelMixin,
               core_views.ObjPermissionMixin):
    """
    Accounts list endpoints.
    """
    model = financial_models.Account
    permission_classes = (AwarnysClientPermissions, )
    serializer_class = categories.AccountSerializer

    def get_queryset(self, account_type):
        accounts = financial_utils\
            .get_accounts_with_types(
                self.request.awarnys_client, account_type)
        return accounts

    def list(self, request, *args, **kwargs):
        """
        List all account objects for current client or for the given
        account type `type_slug`
        """
        type_slug = kwargs.get('type_slug', '')
        if type_slug == 'payment-method':
            types = [financial_models.Account.BANK_TYPE,
                     financial_models.Account.CREDIT_CARD_TYPE]
        elif type_slug == 'payable':
            types = [financial_models.Account.PAYABLE_TYPE]
        elif type_slug == 'receivable':
            types = [financial_models.Account.RECEIVABLE_TYPE]
        else:
            types = [financial_models.Account.BANK_TYPE,
                     financial_models.Account.CREDIT_CARD_TYPE,
                     financial_models.Account.RECEIVABLE_TYPE,
                     financial_models.Account.PAYABLE_TYPE]

        data = self.get_queryset(types)
        return Response(data)


from rest_framework import (
    mixins,
    viewsets,
)
from rest_framework.response import Response

from ..serializers import categories
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.account import views as core_views
from aviation.apps.financial import models as financial_models


class Category(APILoggingMixin,
               viewsets.GenericViewSet,
               mixins.ListModelMixin,
               core_views.ObjPermissionMixin):
    """
    Category (expense and income account) endpoints.
    """
    model = financial_models.Account
    permission_classes = (AwarnysClientPermissions, )
    serializer_class = categories.CategorySerializer

    def get_queryset(self, account_type):
        accounts = self.model.objects\
            .for_client(self.request.awarnys_client)\
            .filter(account_type=account_type)
        if not self.include_inactive:
            accounts = accounts.active()

        # Using the .with_depth() method changes the
        # queryset to a list of (depth, obj) tuples,
        # and places sub-accounts immediately after their parent
        # in the list.
        ordered_accounts = accounts.with_depth()

        # Depth value is not used.
        return [acct for depth, acct in ordered_accounts]

    def list(self, request, *args, **kwargs):
        """
        List expense and income categories.
        Unlike most "list" API endpoints, we return a list
        containing a single element, a dictionary with
        two keys, 'income' and 'expense'. Each of those
        keys contains a list of accounts of that type.

        include_inactive -- adds inactive categories to the list (optional).
        """
        # Omit inactive categories unless explicitly specified.
        self.include_inactive = 'include_inactive' in self.request.GET
        income_queryset = self.get_queryset(financial_models.Account.INCOME_TYPE)
        expense_queryset = self.get_queryset(financial_models.Account.EXPENSE_TYPE)
        income_serializer = categories.CategorySerializer(income_queryset, many=True)
        expense_serializer = categories.CategorySerializer(expense_queryset, many=True)
        data = {'income': income_serializer.data,
                'expense': expense_serializer.data,
                }
        response = Response(data)
        return response
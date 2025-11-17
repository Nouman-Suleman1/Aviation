from rest_framework import serializers

from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.financial import models as financial_models


class AccountSerializer(BaseModelSerializer):
    """
    Account serialization
    """
    # Change the external label for the 'account_type' field.
    type = serializers.CharField(source='account_type')

    class Meta:
        depth = 1
        model = financial_models.Account
        fields = ('id', 'title', 'type')


class CategorySerializer(AccountSerializer):
    """
    Category Account serialization.
    """

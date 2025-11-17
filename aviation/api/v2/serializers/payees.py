from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.expenses.models import Payee


class PayeeSerializer(BaseModelSerializer):
    """
    Payee serializer
    """
    class Meta:
        model = Payee
        fields = ('id',
                  'name',
                  )
        read_only_fields = ('id',)


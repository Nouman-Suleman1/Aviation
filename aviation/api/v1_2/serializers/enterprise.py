from rest_framework import serializers

from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.account import models as account_models
from aviation.apps.enterprise import models as enterprise_models


class CompanySerializer(BaseModelSerializer):
    class Meta:
        depth = 0
        model = enterprise_models.Company


class BillingObjectSerializer(serializers.Serializer):
    """
    Generic serializer for populating billing_object
    on a BillingInfo instance. Since billing_object is a
    GenericForeignKey, we have to manually handle serialization
    and deserialization.
    """
    id = serializers.IntegerField()
    type = serializers.CharField()

    class Meta:
        fields = ('id', 'type')

    def from_native(self, data, files=None):
        billing_type = data.get('type')
        if not billing_type:
            raise Exception('Unexpected type of billing object')

        pk = data.get('id')
        if billing_type == 'company':
            obj = enterprise_models.Company.objects.get(pk=pk)
        else:
            obj = account_models.ClientProfile.objects.get(pk=pk)
        return obj

    def to_native(self, obj):
        """
        Serialize billing info objects
        based on type (ClientProfile or Company).
        """
        data = obj.serialize()
        if isinstance(obj, account_models.ClientProfile):
            data['type'] = 'person'
        else:
            data['type'] = 'company'
        return data


class BillingInfoSerializer(serializers.ModelSerializer):
    """
    Create BillingInfo instances.
    """
    billing_object = BillingObjectSerializer(required=False)
    client = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        depth = 0
        model = enterprise_models.BillingInfo
        fields = ('id', 'name', 'client', 'is_company', 'billing_object',
                  'billing_email', 'billing_cc_email', 'billing_address',
                  'remittance_email', 'remittance_address',
                  'remittance_instructions', 'signature')

    def validate_billing_object(self, attrs, source):
        value = attrs.get(source)
        if value:
            self.billing_object = value
        return attrs

    def save_object(self, obj, **kwargs):
        if hasattr(self, 'billing_object'):
            obj.billing_object = self.billing_object

        obj.save(**kwargs)

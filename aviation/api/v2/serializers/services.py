from rest_framework import serializers
from aviation.apps.services import models as service_models


class ServiceLevelSerializer(serializers.ModelSerializer):
    """
    Serialize Product Categories
    """
    has_invoicing = serializers.SerializerMethodField()
    multiple_companies_allowed = serializers.SerializerMethodField()

    class Meta:
        model = service_models.ServiceLevel
        exclude = (
            'active', 'vertical',
            'invoicing', 'multiple_companies'
        )

    def get_has_invoicing(self, obj):
        return obj.has_invoicing

    def get_multiple_companies_allowed(self, obj):
        return obj.multiple_companies_allowed

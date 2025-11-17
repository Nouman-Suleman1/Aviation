from rest_framework import serializers

from aviation.apps.subscriptions import models as subscription_models
from aviation.api.v2.serializers import services as service_serializers


class SubscriptionSerializer(serializers.ModelSerializer):
    level = service_serializers.ServiceLevelSerializer()
    client = serializers.SerializerMethodField('get_client')

    class Meta:
        model = subscription_models.Subscription
        fields = (
            'id', 'client', 'created_by',
            'date_created', 'level',
        )

    def get_client(self, obj):
        return dict(
            id=obj.client.pk,
            slug=obj.client.slug)

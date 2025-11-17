from rest_framework import fields

from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.account import models as account_models


class ClientProfileSerializer(BaseModelSerializer):
    """
    Client Profile Serializer
    """
    avatar = fields.SerializerMethodField('get_avatar')

    class Meta:
        model = account_models.ClientProfile
        fields = (
            'id',
            'first_name',
            'last_name',
            'email',
        )
        exclude = (
            'user',
            'client',
            'active',
            'user_identity_fields',
            'avatar',
            'billing'
        )

    def get_avatar(self, obj):
        if obj.avatar and obj.avatar.url:
            return obj.avatar.url
        else:
            return ''

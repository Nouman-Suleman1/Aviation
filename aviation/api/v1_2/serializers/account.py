from rest_framework import fields

from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.account import models as account_models


class ClientProfileSerializer(BaseModelSerializer):
    avatar = fields.SerializerMethodField('get_avatar')

    class Meta:
        depth = 0
        model = account_models.ClientProfile
        fields = '__all__'

    def get_avatar(self, obj):
        if obj.avatar and obj.avatar.url:
            return obj.avatar.url
        else:
            return ''
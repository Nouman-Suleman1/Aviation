

from django.contrib.auth import authenticate
from django.utils.translation import gettext_lazy as _

from rest_framework import fields
from rest_framework import serializers

from aviation.api.core.serializers import BaseModelSerializer
from aviation.apps.identities.forms import PasswordResetForm
from aviation.apps.identities.models import Identity
from aviation.apps.account.models import Client, ClientProfile


from rest_framework import serializers


class ClientSerializer(BaseModelSerializer):
    """
    Client serializer
    """
    class Meta:
        model = Client
        fields = ('id',
                  'name',
                  )
        read_only_fields = ('id',)


class ClientProfileSerializer(BaseModelSerializer):
    """
    Serializes `ClientProfile` model.
    """
    client = ClientSerializer(many=False)
    permissions = fields.SerializerMethodField('get_permissions')

    class Meta:
        model = ClientProfile
        fields = ('id',
                  'client',
                  'first_name',
                  'last_name',
                  'email',
                  'permissions',
                  )
        read_only_fields = ('id',)

    def get_permissions(self, obj):
        return [p for p in obj.permissions]


class IdentitySerializer(serializers.ModelSerializer):
    """
    Serializes `Identity` model.
    """
    first_name = serializers.CharField(source='user.first_name')
    last_name = serializers.CharField(source='user.last_name')
    email = serializers.EmailField(source='user.email')
    avatar = fields.SerializerMethodField('get_avatar_url')

    class Meta:
        depth = 1
        model = Identity
        fields = ('first_name',
                  'last_name',
                  'email',
                  'avatar')

    def get_avatar_url(self, obj):
        return obj.avatar.url if obj.avatar and obj.avatar.url else None

    def save_object(self, obj, **kwargs):
        super(IdentitySerializer, self).save_object(obj, **kwargs)
        request = self.context['request']
        data = request.data
        if 'email' in data or 'first_name' in data or 'last_name' in data:
            if 'email' in data:
                obj.user.email = data['email']
            if 'first_name' in data:
                obj.user.first_name = data['first_name']
            if 'last_name' in data:
                obj.user.last_name = data['last_name']
            obj.user.save()


class UserPasswordSerializer(serializers.Serializer):
    """
    Change the user's password
    """
    original_password = serializers.CharField(required=True)
    password = serializers.CharField(required=True)

    def validate(self, data):
        """
        Verify that an existing user is using the proper credentials.
        """
        user = self.context['request'].user
        # verify provided original password
        self.user = authenticate(email=user.email,
                                 password=data['original_password'])
        if not self.user:
            raise serializers.ValidationError(
                _('The original password you entered is not correct.')
            )
        return data

    def save_object(self, obj):
        user = self.context['request'].user
        newQpassword = self.data['password']
        user.set_password(new_password)
        user.save()


class ForgotPasswordSerializer(serializers.Serializer):
    """
    Send forgot password link
    """
    email = serializers.CharField(required=True)

    def save_object(self, obj):
        email = self.data['email']

        request = self.context['request']
        domain = self.context['request'].get_host()

        form = PasswordResetForm({'email': email})
        form.is_valid()
        return form.save(domain_override=domain)

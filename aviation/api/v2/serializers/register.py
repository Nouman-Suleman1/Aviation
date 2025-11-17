import datetime, socket, logging

from rest_framework import serializers

from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import authenticate

from aviation.apps.account import models as account_models
from aviation.apps.account import utils as account_utils
from aviation.apps.authorization import utils as auth_utils
from aviation.apps.services import models as service_models
from aviation.apps.subscriptions import models as subscription_models
from aviation.apps.identities import models as identity_models
from aviation.apps.track.models import CategoryGroup

logger = logging.getLogger(__name__)


class RegistrationSerializer(serializers.Serializer):
    """
    Create a new client, associated with a (perhaps new) user.

    'password' is not required in registration data.
    It is only used for returning field-level validation errors
    if 'password1' and 'password2' do not match.

    After successful serialization, the .user attribute
    is guaranteed to be authenticated.
    """
    first_name = serializers.CharField(required=True, write_only=True)
    last_name = serializers.CharField(required=True, write_only=True)
    email = serializers.EmailField(required=True, write_only=True)
    password = serializers.CharField(required=False, write_only=True)
    password1 = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)
    company = serializers.CharField(required=True, write_only=True)
    short_name = serializers.SlugField(required=True, write_only=True)
    awarnys_service_level = serializers.CharField(required=True,
                                                  write_only=True)
    auth_token = serializers.CharField(read_only=True)
    client_id = serializers.CharField(read_only=True)
    client_slug = serializers.CharField(read_only=True)
    
    def validate_email(self, attrs):
        email = attrs.lower()
        user_model = get_user_model()
        try:
           # Use filter instead of get as there could be existing data already
           user_model.objects.filter(email=email)[0]
           raise serializers.ValidationError(
                _('That email is already in use.')
           )
        except IndexError:
            return attrs
    
    def validate_short_name(self, attrs):
        """
        Lowercase client slug, then verify it is not already taken.
        """
        value = attrs.lower()
        clients = account_models.Client.objects.filter(slug__iexact=value)

        if not clients:
            return attrs

        raise serializers.ValidationError(
            _('That short name is already in use.')
        )

    def validate_awarnys_service_level(self, attrs):
        """
        Ensure the service level is valid.
        """
        try:
            service_level = (service_models.ServiceLevel.objects
                             .prefetch_related('vertical')
                             .get(name=attrs)
                             )
        except service_models.ServiceLevel.DoesNotExist:
            raise serializers.ValidationError(
                _('That service level was not found.')
            )
        self.service_level = service_level
        return attrs

    def validate(self, attrs):
        """
        Verify existing user is using the proper credentials.
        """

        password1 = attrs.get('password1')
        password2 = attrs.get('password2')

        if password1 != password2:
            raise serializers.ValidationError(_('Passwords did not match.'))

        UserModel = get_user_model()
        email = attrs['email']
        try:
            user = UserModel._default_manager.get(email__iexact=email)
        except UserModel.DoesNotExist:
            # No problem, this is a new user!
            self.user = None
        else:
            # found user, verify password
            self.user = authenticate(email=user.email,
                                     password=attrs['password1'])
            if not self.user:
                raise serializers.ValidationError(
                    _('The email address you entered is already in use. '
                      'Please use the login password for that email address'
                      'when creating a new account.')
                )
        return attrs

    def create(self, obj):
        """
        Save the new client/etc.
        """
        if not self.user:
            email = obj.get('email')
            password = obj.get('password1')
            username = account_utils.username_from_email(email)
            user = get_user_model()._default_manager.create_user(
                username=username,
                email=email,
                password=password,
                last_login=datetime.datetime.now()
            )
            user.first_name = obj.get('first_name')
            user.last_name = obj.get('last_name')
            user.save()

        # Use core method to get auth token. This should
        # always work as we either just validated an existing
        # user or created a new user.
        self.user, self.data['auth_token'] = \
            auth_utils.get_auth_token(obj.get('email'),
                                      obj.get('password1'))
        if not self.user:
            raise serializers.ValidationError(
                _('The user could not be authenticated.')
            )

        category_group = CategoryGroup.objects.get(name='Primary')

        # create the client
        # This may have side-effects if project contains
        # a signal handler for Client post_save.
        client = account_models.Client.objects.create(
            name=obj.get('company'), slug=obj.get('short_name'),
            owner=self.user, category_group=category_group
        )
        self._validated_data['client_id'] = "{}".format(client.pk)
        self._validated_data['client_slug'] = client.slug

        profile = client.profiles.create(
            user=self.user, first_name=self.user.first_name,
            last_name=self.user.last_name, email=self.user.email
        )
        profile.permissions_set.update(['edit', 'view'])
        profile.save()

        identity = identity_models.Identity(user=profile.user)
        identity.save()

        subscription_models.Subscription.objects.create(
            client=client,
            created_by=profile.user.identity,
            level=self.service_level
        )

        # figure out why email server is timing out
        try:
            account_utils.send_welcome_emails(profile, client, self.service_level)
        except socket.timeout:
            logger.info('=========email timed out =========')
        return self.user


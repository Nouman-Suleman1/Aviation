from rest_framework import (
    mixins,
    permissions,
    status,
    viewsets,
)
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from ..serializers import identities, jwt as jwt_serializer
from ..apilogger import APILoggingMixin
from aviation.apps.account.models import ClientProfile
from aviation.apps.authorization.auth import OAuthAPIClientTokenAuthentication
from aviation.apps.identities import models as identity_models


class Identity(APILoggingMixin,
               mixins.RetrieveModelMixin,
               mixins.UpdateModelMixin,
               viewsets.GenericViewSet):
    """
    Identity Endpoints
    """
    model = identity_models.Identity
    permission_classes = (permissions.IsAuthenticated, )
    serializer_class = identities.IdentitySerializer

    def get_object(self):
        identity = self.model.objects.select_related()\
            .get(user=self.request.user)
        return identity

    def retrieve(self, request, *args, **kwargs):
        """
        Return Identity record.
        """
        return super(Identity, self).retrieve(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        """
        Update Identity attributes.
        """
        return super(Identity, self).partial_update(request, *args, **kwargs)


class ClientProfiles(APILoggingMixin,
                     mixins.ListModelMixin,
                     viewsets.GenericViewSet):
    """
    List active client profiles.
    """
    model = ClientProfile
    permission_classes = (permissions.IsAuthenticated, )
    serializer_class = identities.ClientProfileSerializer

    # TODO - Remove prints
    def get_queryset(self):
        print(f'self.request.user: {self.request.user}')
        client_profiles = ClientProfile.objects.filter(
            active=True, user=self.request.user)
        print(f'client_profiles: {client_profiles}')
        return client_profiles


class UpdatePassword(APILoggingMixin,
                     viewsets.ViewSet):
    """
    Update Identity password.

    -- original_password
    -- password
    """
    permission_classes = (permissions.IsAuthenticated, )

    def change_password(self, request):
        serializer = identities.UserPasswordSerializer(
            data=request.data, context={'request': self.request})
        if not serializer.is_valid():
            return Response(serializer.errors,
                            status=status.HTTP_400_BAD_REQUEST)
        else:
            serializer.save()
            return Response(status=status.HTTP_200_OK)


class ForgotPassword(APILoggingMixin,
                     viewsets.ViewSet):
    """
    Send forgot password link.

    -- email
    """
    permission_classes = ()

    def forgot_password(self, request):
        serializer = identities.ForgotPasswordSerializer(
            data=request.data, context={'request': self.request})
        if not serializer.is_valid():
            return Response(serializer.errors,
                            status=status.HTTP_400_BAD_REQUEST)
        else:
            serializer.save()
            return Response(status=status.HTTP_200_OK)


class ObtainJSONWebToken(APILoggingMixin,
                         TokenObtainPairView):
    """
    Overriding rest-framework-jwt class to include
    authentication and permission classes.
    """
    authentication_classes = (OAuthAPIClientTokenAuthentication, )
    permission_classes = (permissions.IsAuthenticated, )
    serializer_class = jwt_serializer.TokenObtainPairSerializer

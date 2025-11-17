from django.urls import reverse
from rest_framework import (mixins, parsers, renderers, status, viewsets)
from rest_framework.response import Response

from ..serializers.register import RegistrationSerializer
from aviation.api.v2.apilogger import APILoggingMixin
from aviation.apps.account import utils


class Registration(APILoggingMixin, viewsets.ViewSet):
    """
    Register a new client account.
    This may also create a new user.
    """
    authentication_classes = ()
    permission_classes = ()
    parser_classes = (parsers.FormParser, parsers.JSONParser,)
    renderer_classes = (renderers.JSONRenderer,)
    serializer_class = RegistrationSerializer

    def register(self, request, *args, **kwargs):
        """
        Register a new aviation Client.
        """

        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()

            utils.clear_clients_list_cache(request)

            serializer.validated_data['redirect_url'] = utils.create_client_path(
                serializer.validated_data['client_slug'],
                reverse('marketing-welcome'))
            serializer.validated_data['login_url'] = utils.create_client_path(
                serializer.validated_data['client_slug'],
                reverse('client-session-login'))

            return Response(serializer.validated_data, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.errors,
                            status=status.HTTP_400_BAD_REQUEST)

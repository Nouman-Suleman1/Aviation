# api/auth.py
import base64

from rest_framework import (
    authentication,
    exceptions,
)

from aviation.apps.authorization.models import OAuthClient


class OAuthAPIClientTokenAuthentication(authentication.BaseAuthentication):
    """
    Authentication class for our API Clients.
    """

    def authenticate(self, request):
        """
        DRF-based API client authentication.
        """
        if 'HTTP_AUTHORIZATION' not in request.META:
            return None

        # Ensure this is a known API client.
        client_id, client_secret = self.get_client_auth(request)
        if not client_id:
            raise exceptions.AuthenticationFailed('No such API client')
        try:
            oauth_client = OAuthClient.objects.get(
                client_id=client_id, client_secret=client_secret)
        except OAuthClient.DoesNotExist:
            raise exceptions.AuthenticationFailed('No such API client')

        # Since we are authenticating an API client,
        # return the OAuthClient object rather than a user.
        return (oauth_client, None)

    def get_client_auth(self, request):
        """
        Obtain client id and secret via client api key.
        """
        auth = request.META['HTTP_AUTHORIZATION'].split()
        if len(auth) == 2 and auth[0].lower() == "basic":
            try:
                decoded = base64.b64decode(auth[1])
            except TypeError:
                return None, None

            bits = decoded.split(b':')
            if len(bits) != 2:
                return None, None
            client_id, client_secret = bits
            return client_id, client_secret
        else:
            return None, None

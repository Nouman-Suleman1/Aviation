from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed
from django.utils.translation import gettext_lazy as _
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

class JWTTokenAuthentication(JWTAuthentication):
    """
    Token based authentication using the JSON Web Token standard.
    Clients should authenticate by passing the token key in the "Authorization"
    HTTP header, prepended with the string specified in the setting
    `JWT_AUTH_HEADER_PREFIX`. For example:
        Authorization: Bearer eyJhbGciOiAiSFMyNTYiLCAidHlwIj
    """
    def authenticate(self, request):
        """
        Authenticate the request and return a two-tuple of (user, token).
        """
        # Use the parent class to extract and validate the token
        try:
            user, token = super().authenticate(request)
        except InvalidToken as e:
            raise AuthenticationFailed(_('Invalid token.'))
        except TokenError as e:
            raise AuthenticationFailed(_('Token error.'))

        # Check if the user is active
        if not user.is_active:
            raise AuthenticationFailed(_('User is inactive.'))

        return user, token

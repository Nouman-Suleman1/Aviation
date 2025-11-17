from django.contrib.auth import get_user_model
from rest_framework import exceptions as rest_exceptions
from rest_framework_simplejwt.authentication import JWTAuthentication as JSONWebTokenAuthentication


class EmailBackend(object):
    """
    Authenticates against django.contrib.auth.models, using the e-mail address
    rather than the username.

    """
    supports_anonymous_user = False
    supports_object_permissions = False
    supports_inactive_user = False

    def authenticate(self, request, username=None, email=None, password=None):
        """
        Authenticate against the django.contrib.auth User model using a
        "password" attribute and either the common "username" or an explicit
        "email" argument.

        It is best practice when using this backend that e-mail addresses are
        kept unique, but this is not a requirement.

        This backend iterates through each User which e-mail matches (case
        insensitively) and return the first which password matches.

        """
        email = email or username
        if email and password:
            UserModel = get_user_model()
            for user in UserModel._default_manager.filter(email__iexact=email):
                if user.check_password(password):
                    return user

    def get_user(self, user_id):
        """
        Returns a User that matches `user_id` or nothing.

        """
        UserModel = get_user_model()
        try:
            return (UserModel._default_manager.order_by()
                    .select_related('identity').get(pk=user_id))
        except UserModel.DoesNotExist:
            pass


class JWTAuthentication(JSONWebTokenAuthentication):
    """
    Authenticates user via JWT authentication.
    """

    def authenticate(self, request):
        """
        Authenticate against the django.contrib.auth User model using
        rest_framework_jwt authentication.
        """
        user = auth = None
        try:
            auth_result = super(JWTAuthentication, self).authenticate(request)
            if auth_result:
                user, auth = auth_result
        except rest_exceptions.AuthenticationFailed:
            # JWT auth failed. Allow other authenticators a chance.
            pass

        return user, auth

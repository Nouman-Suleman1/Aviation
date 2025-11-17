from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


def get_auth_token(username, password):
    """
    Returns a User and auth token after successful validation
    of username and password credentials.
    """
    auth_serializer = TokenObtainPairSerializer(data={'username': username, 'password': password})
    if auth_serializer.is_valid():
        user = auth_serializer.user
        token = auth_serializer.validated_data['access']
    else:
        user = None
        token = None
    return (user, token)

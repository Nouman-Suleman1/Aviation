from aviation.api.core.middleware import NoAPIMiddleware
from aviation.apps.identities.auth import JWTAuthentication

class NoAPIJWTAuthenticationMiddleware(NoAPIMiddleware):
    def __init__(self, get_response):
        super().__init__(get_response)
        self.get_response = get_response

    def __call__(self, request):
        user, token = JWTAuthentication().authenticate(request)
        if user:
            request.user = user
            request.auth_token = token

        response = self.get_response(request)

        if hasattr(request, 'auth_token'):
            response.set_cookie('JWT', request.auth_token, httponly=True)

        return response

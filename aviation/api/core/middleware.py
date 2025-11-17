from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.auth.middleware import AuthenticationMiddleware
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.admindocs.middleware import XViewMiddleware
from django.middleware.locale import LocaleMiddleware
from django.utils.deprecation import MiddlewareMixin

class NoAPIMiddleware(MiddlewareMixin):
    def __init__(self, get_response):
        super().__init__(get_response)
        self.get_response = get_response

    def __call__(self, request):
        if not self.is_api_request(request):
            if hasattr(super(), '__call__'):
                response = super().__call__(request)
                if response:
                    return response

        return self.get_response(request)

    # def process_request(self, request):
    #     pass

    # def process_response(self, request, response):
    #     pass

    # def process_view(self, request, view_func, view_args, view_kwargs):
    #     pass

    # def process_template_response(self, request, response):
    #     pass

    # def process_exception(self, request, exception):
    #     pass

    def is_api_request(self, request):
        return request.path_info.startswith('/api/')

class NoAPISessionMiddleware(NoAPIMiddleware, SessionMiddleware):
    pass

class NoAPIAuthenticationMiddleware(NoAPIMiddleware, AuthenticationMiddleware):
    pass

class NoAPIMessageMiddleware(NoAPIMiddleware, MessageMiddleware):
    pass

class NoAPIXViewMiddleware(NoAPIMiddleware, XViewMiddleware):
    pass

class NoAPILocaleMiddleware(NoAPIMiddleware, LocaleMiddleware):
    pass

import logging
from rest_framework import exceptions

logger = logging.getLogger(__name__)

class APILoggingMixin:
    """
    Mixin class overrides DRF APIView.initial() and
    APIView.finalize_response() in order to log
    information about API requests and responses.
    """

    def log_request(self, request):
        extra = self._build_common_extra(request)
        extra['type'] = 'request'

        try:
            data = request.data
        except exceptions.ParseError:
            extra['data'] = '<data parse error>'
            logger.warning("API", extra=extra, exc_info=True)
        else:
            extra['data'] = data
            logger.info("API", extra=extra)

    def log_response(self, request, response):
        extra = self._build_common_extra(request)
        extra['type'] = 'response'
        extra['data'] = request.data
        extra['response'] = response.content
        logger.info("API", extra=extra)

    def _build_common_extra(self, request):
        profile = request.user_profile \
            if hasattr(request, 'user_profile') else None
        client = request.awarnys_client \
            if hasattr(request, 'awarnys_client') else None

        profile_name = profile.public['name'] if profile else 'None'
        profile_pk = profile.pk if profile else 0
        client_name = '{}'.format(client) if client else 'None'
        client_pk = client.pk if client else 0

        extra = {
            'method': request.method,
            'path': request.path,
            'client_name': client_name,
            'client_pk': client_pk,
            'profile_name': profile_name,
            'profile_pk': profile_pk,
        }

        return extra

    def initial(self, request, *args, **kwargs):
        self.log_request(request)
        super().initial(request, *args, **kwargs)

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if hasattr(response, 'render'):
            response.render()
        self.log_response(request, response)
        return response

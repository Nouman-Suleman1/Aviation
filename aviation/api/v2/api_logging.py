import logging
from functools import wraps
from rest_framework import exceptions
from rest_framework.response import Response

logger = logging.getLogger(__name__)

def api_logging(view_func):
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        # Log the request
        log_request(request)
        
        # Execute the view and capture the response
        response = view_func(request, *args, **kwargs)

        # Ensure response is rendered (necessary for accessing response.content)
        if hasattr(response, 'render'):
            response.render()

        # Log the response
        log_response(request, response)

        return response

    return wrapped_view

def log_request(request):
    """
    Log the API request data.
    """
    extra = _build_common_extra(request)
    extra['type'] = 'request'

    try:
        data = request.data
    except exceptions.ParseError:
        extra['data'] = '<data parse error>'
        logger.warning("API", extra=extra, exc_info=True)
    else:
        extra['data'] = data
        logger.info("API", extra=extra)

def log_response(request, response):
    """
    Log the API response data.
    """
    extra = _build_common_extra(request)
    extra['type'] = 'response'
    extra['data'] = request.data
    extra['response'] = response.content
    logger.info("API", extra=extra)

def _build_common_extra(request):
    profile = getattr(request, 'user_profile', None)
    client = getattr(request, 'awarnys_client', None)

    profile_name = profile.public['name'] if profile else 'None'
    profile_pk = profile.pk if profile else 0
    client_name = str(client) if client else 'None'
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
from rest_framework import (
    exceptions, status
)
from rest_framework.views import exception_handler


class APIException(exceptions.APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Error'

    def __init__(self, detail=None, status_code=400):
        self.status_code = status_code or self.status_code
        self.detail = detail or self.default_detail


def api_exception(message=None, status_code=None):
    """
    Utility method to easily create APIExceptions
    within our API endpoints.

    Handles creating Response object and returning JSON
    response informinng requestor of error that occurred.
    """
    if message:
        raise APIException(detail={'message': message}, status_code=status_code)
    else:
        raise APIException(status_code=status_code)


def api_exception_handler(exc, extra_params=None):
    """
    Custom exception handler to inject our standard of
    JSON error responses to the requestor.

    See: http://django-rest-framework.org/api-guide/exceptions.html
    """
    # Call REST framework's default exception handler first,
    # to get the standard error response.
    response = exception_handler(exc, context=None)

    # Add exception detail information
    # (might be dictionary, might be string)
    # to response.
    if response is not None:
        if hasattr(exc, "detail"):
            if isinstance(exc.detail, dict):
                response.data = exc.detail
            else:
                response.data = {'detail': exc.detail}
            response.data['status'] = 'error'
    return response

from django import http
from django.utils.functional import wraps


def check_service_level_invoicing(view_func):
    """
    Decorator to check if the user's ServiceLevel has invoicing enabled.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not getattr(request.awarnys_service_level, 'has_invoicing', False):
            raise http.Http404()
        return view_func(request, *args, **kwargs)
    
    return _wrapped_view

from django.contrib import messages
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.http import HttpResponseRedirect
from django.utils.http import urlquote
try:
    from functools import wraps
except ImportError:
    from django.utils.functional import wraps


def login_required_with_message(message, message_level=messages.INFO,
                    redirect_field_name=REDIRECT_FIELD_NAME, login_url=None):
    """
    Decorator for views that checks that the user is logged in, redirecting
    to the log-in page if necessary.

    If a message is provided, ``contrib.messages`` will be used to pass this
    message along to the user.

    """

    def decorator(view_func):

        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if request.user.is_authenticated:
                return view_func(request, *args, **kwargs)
            if message:
                messages.add_message(request, message_level, message)
            url = login_url
            if not url:
                from django.conf import settings
                url = settings.LOGIN_URL
            path = urlquote(request.get_full_path())
            tup = url, redirect_field_name, path
            return HttpResponseRedirect('%s?%s=%s' % tup)

        return _wrapped_view

    return decorator

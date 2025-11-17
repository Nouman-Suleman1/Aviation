from django import http
from django.contrib import messages
from django.urls import reverse
from django.utils.functional import wraps
from django.utils.translation import gettext
from django.shortcuts import get_object_or_404
from aviation.apps.track import models as core_models
from aviation.apps.track.exceptions import Bail

def bail_handler(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            return view_func(request, *args, **kwargs)
        except Bail as e:
            if e.msg:
                messages.error(request, e.msg)
            return http.HttpResponseRedirect(e.url)
    return wrapper
from django import http
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse_lazy
from django.utils.functional import wraps
from django.shortcuts import redirect

from aviation.apps.account import utils


def non_client_view(func):
    """
    A decorator that redirects the current user to the non-client url if
    currently looking at a client-specific url.

    """

    @wraps(func)
    def dec(request, *args, **kwargs):
        slug = utils.get_client_slug_from_request(request)
        if slug:
            return utils.redirect_to_non_client(request)
        return func(request, *args, **kwargs)

    return dec


def client_view(func):
    """
    A decorator that redirects to the user's dashboard if viewing a url
    that does not match the client or that the user doesn't have a profile
    with.

    """

    @wraps(func)
    def dec(request, *args, **kwargs):
        if not request.user.is_authenticated:
            url = '{0}?next={1}'.format(settings.LOGIN_URL, request.path)
            return http.HttpResponseRedirect(url)

        if not request.user_profile:
            return utils.redirect_to_non_client(
                request, url=reverse_lazy('dashboard-dashboard'))
        return func(request, *args, **kwargs)

    return dec

def check_client_only(view_func):
    """
    Redirect to the user's dashboard if viewing a URL that does not match the client 
    or that the user doesn't have a profile with.
    """
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            url = '{0}?next={1}'.format(settings.LOGIN_URL, request.path)
            return redirect(url)
        
        if request.user_profile:
            return view_func(request, *args, **kwargs)

        if len(request.awarnys_client_list['client_list']) == 1:
            return utils.redirect_to_client(
                request, request.awarnys_client_list['client_list'][0].slug)
        else:
            return utils.redirect_to_non_client(request,
                                                url=reverse_lazy('choose-client'))
    return wrapped_view



def client_permission_required(perm):
    """
    Check that the current user profile has the ``perm`` permission.

    """

    def inner(func):

        @wraps(func)
        def dec(request, *args, **kwargs):
            if not perm in request.user_profile.client_permissions:
                raise http.Http404
            return func(request, *args, **kwargs)

        return dec

    return inner

def check_permission(user, obj=None, permission=None):
    if not permission:
        raise ImproperlyConfigured("The 'permission' attribute was not set.")
    if obj:
        return user.has_perm(permission, obj)
    return utils.get_profile_permissions(user.user_profile, permission)

def get_object_with_permission(view_func, permission=None):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        obj = view_func(request, *args, **kwargs)
        if not check_permission(request.user, obj=obj, permission=permission):
            raise http.Http404
        return obj
    return wrapper
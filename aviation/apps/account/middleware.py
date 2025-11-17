import logging
import re

from django.conf import settings
from django.contrib.sites.models import Site
from django.urls import get_script_prefix, set_script_prefix, is_valid_path
from aviation.api.core.middleware import NoAPIMiddleware
from aviation.apps.account import utils
from aviation.apps.account.models import Client as client_model

logger = logging.getLogger(__name__)

CLIENT_ID_REGEX = re.compile(
    "\/(client\/\d+)\/",
    re.UNICODE
)

class _CheckIfInstalled(object):
    def __get__(self, instance, owner):
        path = '%s.%s' % (owner.__module__, owner.__name__)
        return path in settings.MIDDLEWARE

class SubdomainMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.awarnys_client_slug = None
        host = request.get_host()
        if (host.split('/', 1)[0] != Site.objects.get_current().domain
                and '.' in host):
            request.awarnys_client_slug = host.split('.')[0]
        return self.get_response(request)

    installed = _CheckIfInstalled()

class PathBasedClientMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.awarnys_client_id = None
        request.awarnys_client_slug = None

        if request.path_info:
            prefix = None

            match = CLIENT_ID_REGEX.search(request.path_info)
            if match and match.start() == 0:
                prefix = match.group(1)
                request.awarnys_client_id = int(prefix.split('/')[1])
                path_info = request.path_info[match.end() - 1:]
            else:
                if is_valid_path(request.path_info):
                    return self.get_response(request)

                slash = request.path_info[1:].find('/') + 1
                if slash:
                    slug = request.path_info[1:slash]
                    path_info = request.path_info[slash:]
                else:
                    slug = request.path_info[1:]
                    path_info = '/'

                request.awarnys_client_slug = slug
                prefix = slug

            if prefix:
                script_prefix = get_script_prefix()
                if script_prefix != '/{0}/'.format(prefix):
                    request.non_client_prefix = script_prefix
                    set_script_prefix(script_prefix + prefix)

                request.path_info = path_info

        response = self.get_response(request)

        if hasattr(request, 'non_client_prefix'):
            set_script_prefix(request.non_client_prefix)
            del request.non_client_prefix

        return response

    installed = _CheckIfInstalled()

class LazyObject:
    cache_key = '_cached_value'

    def __get__(self, request, obj_type=None):
        if not hasattr(request, self.cache_key):
            value = self.get_value(request)
            if value is None:
                return
            setattr(request, self.cache_key, value)
        return getattr(request, self.cache_key)

    def get_value(self, request):
        raise NotImplementedError()

class LazyClient(LazyObject):
    cache_key = '_cached_awarnys_client'

    def get_value(self, request):
        return utils.get_client_from_request(request)

class LazyClientList(LazyObject):
    cache_key = '_cached_client_list'

    def get_value(self, request):
        profile_dict = utils.get_profiles(request.user)
        clients = list(profile_dict.keys())
        sorted(clients, key=lambda k: str(k).lower())
        client_list = []
        owned = False
        for client in clients:
            if (client != request.awarnys_client and
                    client.status in [client_model.TRIAL, client_model.ACTIVE]):
                client_list.append(client)
            if client.owner == request.user:
                owned = True
        return {
            'client_list': client_list,
            'owned': owned,
        }

class LazyProfile(LazyObject):
    cache_key = '_cached_user_profile'

    def get_value(self, request, obj_type=None):
        client = getattr(request, 'awarnys_client', None)
        if client:
            return utils.get_profiles(request.user).get(client)

class ClientMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.__class__.awarnys_client = LazyClient()
        request.__class__.awarnys_client_list = LazyClientList()
        request.__class__.user_profile = LazyProfile()
        return self.get_response(request)

class LoggingMiddleware(NoAPIMiddleware):
    def __init__(self, get_response):
        super().__init__(get_response)
        self.get_response = get_response

    def process_view(self, request, view_func, view_args, view_kwargs):
        if self.is_api_request(request):
            logger.info("API {}".format(request))
            return

        extra = self._build_common_extra(request)
        extra['type'] = 'request'
        extra['view_func'] = "{}.{}".format(view_func.__module__,
                                            view_func.__name__)
        extra['view_args'] = view_args
        extra['view_kwargs'] = view_kwargs

        try:
            data = request.GET
        except:
            pass
        else:
            extra['get_data'] = data

        logger.info("REQUEST {} {}".format(extra['view_func'], extra['view_args']), extra=extra)

    def process_response(self, request, response):
        if self.is_api_request(request):
            return response

        extra = self._build_common_extra(request)
        extra['type'] = 'response'
        extra['status_code'] = response.status_code
        if not response.streaming:
            extra['content_size'] = len(response.content)

        try:
            data = request.GET
        except:
            pass
        else:
            extra['get_data'] = data

        logger.info("RESPONSE {}: {}".format(extra['type'], extra['status_code']), extra=extra)
        return response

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

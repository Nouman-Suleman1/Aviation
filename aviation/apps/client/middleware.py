from rest_framework.renderers import JSONRenderer

from django.utils.safestring import mark_safe
from django.utils.deprecation import MiddlewareMixin

from aviation.apps.client import utils
from aviation.api.v2.serializers.services import ServiceLevelSerializer
from aviation.apps.account.middleware import LazyObject


class LazyServiceLevel(LazyObject):
    """
    Cache the service level
    """
    cache_key = '_cached_service_level'

    def get_value(self, request):
        client = getattr(request, 'awarnys_client', None)

        class FakeyServiceLevel:
            has_invoicing = False
            multiple_companies_allowed = False

        if client:
            try:
                return client.subscription.level
            except:
                return FakeyServiceLevel()

        return FakeyServiceLevel()


class LazyServiceLevelSerialized(LazyObject):
    """
    Cache the serialized service level of the client
    for use in javascript
    """
    cache_key = '_cached_service_level_serialized'

    def get_value(self, request):
        client = getattr(request, 'awarnys_client', None)

        if client:
            service_level = client.subscription.level
            serializer = ServiceLevelSerializer(service_level)
            ren = JSONRenderer()
            # service_level_serialized = mark_safe(ren.render(serializer.data))
            return ren.render(serializer.data).decode('utf-8')
            # return service_level_serialized


class LegacyClient(LazyObject):
    cache_key = '_cached_legacy_client'

    def get_value(self, request, obj_type=None):
        return utils.get_legacy_client()


class ServiceLevelMiddleware(MiddlewareMixin):

    def process_request(self, request):
        """
        Add the client and user profile to the request (as ``awarnys_client``
        and ``user_profile`` properties, respectively)

        If not viewing a client, ``awarnys_client`` will be ``None``.
        In the same way, if the user does not have a profile
        with the current client client, ``user_profile`` will be ``None``.

        """
        request.__class__.awarnys_service_level = LazyServiceLevel()
        request.__class__.awarnys_service_level_serialized = LazyServiceLevelSerialized()
        request.__class__.legacy_client = LegacyClient()

from django import template
from django.conf import settings
from aviation.api.v2.serializers import services
from aviation.apps.services import models as service_models
from aviation.apps.track import models as track_models
from django.utils.safestring import mark_safe
from rest_framework.renderers import JSONRenderer

register = template.Library()

@register.simple_tag
def get_service_levels():
    """
    Render service levels

    Example usage::

        {% get_service_levels %}
    """
    vertical = track_models.CategoryGroup.objects.get(
        name=settings.SERVICE_LEVEL_VERTICAL)
    qs = service_models.ServiceLevel.objects.active(
        category_group=vertical)
    serializer = services.ServiceLevelSerializer(qs, many=True)

    ren = JSONRenderer()

    return mark_safe(ren.render(serializer.data).decode("utf-8"))

from django import template
from django.utils.safestring import mark_safe
from aviation.api.v1_2.serializers import subscriptions
from rest_framework.renderers import JSONRenderer

register = template.Library()

@register.simple_tag(takes_context=True)
def get_subscription(context, request):
    """
    Render the clients current subscription as a JSON object
    """
    ren = JSONRenderer()
    if not request.awarnys_service_level:
        return mark_safe(ren.render({}))

    serializer = subscriptions.SubscriptionSerializer(
        request.awarnys_client.subscription)
    return mark_safe(ren.render(serializer.data))

from django import template
from django.utils.safestring import mark_safe
from rest_framework.renderers import JSONRenderer
from aviation.api.v2.serializers import identities as client_serializers
from aviation.apps.account import models

register = template.Library()

@register.simple_tag(takes_context=True)
def get_serialized_client(context, client):
    """
    Render serialized client.
    """
    assert isinstance(client, models.Client)
    serializer = client_serializers.ClientSerializer(client)
    ren = JSONRenderer()
    if serializer.is_valid():
        return mark_safe(ren.render(serializer.data))
    else:
        return ''

@register.simple_tag(takes_context=True)
def get_profile(context, client, user):
    """
    Adds a given user's profile for the current client to the context.

    If no matching profile is found, the context variable will be set to
    ``''``.
    """
    found_profile = ''
    for profile in client.profiles.all():
        if profile.user == user:
            found_profile = profile
            break
    context['var'] = found_profile
    return ''

@register.simple_tag(takes_context=True)
def get_profiles(context, client):
    """
    This tag returns a queryset of ClientProfiles related to a specific
    client to the template context.
    """
    return models.ClientProfile.objects.for_client(client)\
        .select_related('user', 'user__identity')\
        .active_only()

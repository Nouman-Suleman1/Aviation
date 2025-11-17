"""
Collaborate template tags
"""
from django import template

from aviation.apps.collaborate import models

register = template.Library()


@register.filter
def is_collaborator(profile, obj):
    """
    Check if a client profile is a collaborator on an object.

    Example::

        {% if profile|is_collaborator:expense %}class="collaborator"{% endif %}
    """
    if not isinstance(obj, models.Collaboration):
        return False
    return obj.is_collaborator(profile)

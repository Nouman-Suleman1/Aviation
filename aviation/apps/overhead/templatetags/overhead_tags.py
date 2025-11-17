from django import template
from aviation.apps.overhead import utils

register = template.Library()

@register.simple_tag
def overhead_info(obj):
    """
    Adds an ``overhead_info``

    Example usage:

    {% overhead_info <object> %}
    """
    return utils.OverheadInfo(obj)

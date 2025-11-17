from django import template
from aviation.apps.vehicles import utils

register = template.Library()

@register.simple_tag(takes_context=True)
def aircraft_info(context, obj):
    """
    Adds an ``aircraft_info`` dictionary to the context containing information
    about the aircraft object.
    """
    return utils.AircraftInfo(obj)

from django import template
from aviation.apps.trip import utils

register = template.Library()

@register.simple_tag(takes_context=True)
def trip_totals(context):
    """
    Adds a ``trip_totals`` dictionary to the context containing grouped
    totals of different types of trips.
    """

    user_profile = context['profile']
    context['trip_totals'] = utils.get_all_trips(user_profile)
    return ''

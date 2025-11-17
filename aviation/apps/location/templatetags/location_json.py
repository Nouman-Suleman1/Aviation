"""
Location id to safe json template tag.
"""
import json

from django import template
from django.utils.safestring import mark_safe

from aviation.apps.location.forms import location_qs

register = template.Library()


def locid2safejson(request, location_id):
    """
    Location id to safe json.
    """
    if location_id:
        qs = location_qs(request)
        tokens = [{'id': l.id, 'name': l.verbose_name()}
                   for l in qs.filter(id=location_id)]
    else:
        tokens = []

    return mark_safe(json.dumps(tokens))

register.filter('location_json', locid2safejson)

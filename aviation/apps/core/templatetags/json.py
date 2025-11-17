
from decimal import Decimal
import datetime
import json
import jsonit.encoder

from django import template
from django.template.defaultfilters import floatformat
from django.db.models.query import QuerySet

from aviation.apps.core.utils import date_format

register = template.Library()


class SerializeAwareEncoder(jsonit.encoder.JsonitEncoder):
    """
    An enhanced JSON encoder that can dump querysets and Decimal objects, and
    checks for a ``serialize`` method on each object, calling that first.
    """
    default_encoders = (
        (datetime.date, lambda d: date_format(d)),
    ) + jsonit.encoder.JsonitEncoder.default_encoders + (
        (Decimal, lambda d: floatformat(d, 2)),
        (QuerySet, list),
    )

    def default(self, o):
        """
        If it exists, call the object's serialize method.
        """
        if hasattr(o, 'serialize') and callable(o.serialize):
            try:
                o = o.serialize()
            except TypeError:
                pass
            else:
                # Encode the data so that child objects are recursively
                # serialized. This requires load the resulting JSON string back
                # into a standard object so it's not double-encoded.
                return json.loads(self.encode(o))
        return super(SerializeAwareEncoder, self).default(o)

class JSONize(template.Node):
    """
    Converts an object to a JSON string.

    Any objects with a ``serialize`` method, will have that called before
    dumping that object to JSON.

    For example::

        {% jsonize dict %}
        {% jsonize obj %}

    For readable output, use the ``pretty`` argument::

        {% jsonize queryset pretty %}
    """

    def __init__(self, obj, pretty=False):
        self.obj = obj
        self.pretty = pretty

    def render(self, context):
        indent = 2 if self.pretty else None
        data = self.obj.resolve(context)
        return SerializeAwareEncoder(indent=indent).encode(data)


@register.tag('jsonize')
def do_jsonize(parser, token):
    """
    Parses the tag arguments and passes them to the tag's node.
    """
    bits = token.split_contents()
    tag_name = bits[0]
    obj = parser.compile_filter(bits[1])
    pretty = False
    if len(bits) > 2:
        if bits[2] == 'pretty':
            pretty = True
    return JSONize(obj, pretty)

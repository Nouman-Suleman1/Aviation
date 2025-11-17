from django import template
from django.forms.fields import FileField
from django.forms import BoundField
import collections

register = template.Library()


@register.filter
def field_value(bound_field):
    """
    Returns the value of a BoundField.

    """
    if not isinstance(bound_field, BoundField):
        return bound_field
    if not bound_field.form.is_bound:
        data = bound_field.form.initial.get(bound_field.name,
                                            bound_field.field.initial)
        if isinstance(data, collections.Callable):
            data = data()
    else:
        if isinstance(bound_field.field, FileField) and bound_field.data is None:
            data = bound_field.form.initial.get(bound_field.name,
                                                bound_field.field.initial)
        else:
            data = bound_field.data
    return bound_field.field.prepare_value(data)

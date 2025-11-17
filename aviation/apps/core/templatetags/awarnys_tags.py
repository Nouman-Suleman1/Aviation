from django import template
from django.contrib.contenttypes.models import ContentType
from django.core import exceptions
from django.urls import reverse
from django.core.exceptions import FieldDoesNotExist
from django.db.models.fields.related import ForeignKey
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.utils.translation import gettext
from aviation.apps.core import utils

register = template.Library()

@register.simple_tag(takes_context=True)
def get_change(context, obj, change):
    model = obj.__class__
    try:
        field = model._meta.get_field(change['name'])
    except FieldDoesNotExist:
        value = change['value']
        context['field_name'] = change['name']
    else:
        context['field_name'] = field.verbose_name
        value = field.to_python(change['value'])
        if isinstance(field, ForeignKey):
            qs = field.remote_field.model._default_manager.filter(
                **{field.remote_field.field_name: value}
            )
            try:
                value = qs.get()
            except (exceptions.ObjectDoesNotExist, exceptions.MultipleObjectsReturned):
                value = gettext("<removed %(object)s>") % {
                    'object': field.remote_field.model._meta.verbose_name
                }
    context['value'] = value
    return ''

@register.filter(name='info')
def get_info(obj):
    """
    Return the Awarnys information about an object.
    """
    return utils.info(obj)

@register.simple_tag
def activity_refresh_url(obj):
    """
    Return the url to refresh the activity stream for this object.
    """
    ct = ContentType.objects.get_for_model(obj)
    return reverse(
        'refresh_activities',
        kwargs={'app': ct.app_label, 'model': ct.model, 'pk': obj.pk}
    )

@register.simple_tag
def display_activity_stream(activity):
    timestamp = activity.timestamp.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S %Z')
    return mark_safe(f"<a href='/'>{activity.actor}</a> {activity.verb} <a href='/'>{activity.action_object}</a> {activity.target or ''} at {timestamp}")

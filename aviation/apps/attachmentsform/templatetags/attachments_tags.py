from django import template
from aviation.apps.attachmentsform.models import Attachment

register = template.Library()


@register.filter
def attachments(object):
    """
    Returns a QuerySet of Attachment instances belonging to an object.

    Syntax::

        {% for attachment in obj|attachments %}
            {{ attachment.attachment_file.url }}
        {% endfor %}

    """
    return Attachment.objects.attachments_for_object(object)

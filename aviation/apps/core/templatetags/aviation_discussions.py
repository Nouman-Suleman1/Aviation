from django import template
from aviation.apps.core import utils as core_utils

register = template.Library()

@register.simple_tag(takes_context=False)
def actionable_by_profile(comment, profile):
    """
    Accepts a Discussion instance and a ClientProfile and returns
    True if said profile can take action on the comment.

    Format and Usage:
        {% actionable_by_profile comment profile as actionable %}
        {% if actionable %}
            {# display comment action icon for complete/clear #}
            ...
        {% endif %}
    """
    return core_utils.actionable_by_profile(comment, profile)

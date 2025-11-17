"""
Date helpers
"""

import datetime
from django.conf import settings
from django.utils import timezone


def make_date_lookup_arg(value):
    """
    Not taking credit for this, as it's completely ripped off from
    django.views.generic.dates:DateMixin._make_date_lookup_arg

    However, it's in a class, and it is handy to use this outside
    of generic views.
    """
    value = datetime.datetime.combine(value, datetime.time.min)

    if settings.USE_TZ:
        value = timezone.make_aware(
            value, timezone.get_current_timezone())

    return value

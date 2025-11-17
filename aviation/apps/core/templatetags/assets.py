import os
from django import template
from django.contrib.staticfiles.storage import staticfiles_storage

register = template.Library()

@register.simple_tag(takes_context=False)
def cache_asset(file_):
    """
    Alter the URL to a static asset so browser caches can be more easily
    busted.

    Rewriting will need to be done in the web server.
    """

    if not staticfiles_storage.exists(file_):
        # return the path when in "development"
        return staticfiles_storage.url(file_)

    try:
        mtime = staticfiles_storage.modified_time(file_)
    except OSError:
        # this probably shouldn't happen, but better to catch it if
        # it does.
        return staticfiles_storage.url(file_)

    url = staticfiles_storage.url(file_)
    parts = os.path.splitext(url)
    mdate = '{0}{1}{2}{3}{4}{5}'.format(
        mtime.year,
        mtime.month,
        mtime.day,
        mtime.hour,
        mtime.minute,
        mtime.second
    )

    return '{0}.{1}{2}'.format(
        parts[0],
        mdate,
        parts[1]
    )

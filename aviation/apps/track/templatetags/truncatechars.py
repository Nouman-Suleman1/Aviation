from django import template

register = template.Library()

@register.filter
def truncatechars(value, arg, ellipsis='...'):
    """
    Truncates a string after a certain number of characters.
    If the string is truncated, `ellipsis` is appended to the end.

    Argument: Maximum number of chars to return (including ellipsis if needed).

    Usage: {{ "some text to be truncated"|trunc:12 }}
      Result: "some text..."
    """
    try:
        int(arg)
    except ValueError: # Invalid literal for int().
        return value # Fail silently.
    if not isinstance(value, str):
        value = str(value)
    trim_str = lambda x, limit=arg: limit is not None and \
             (len(x) > limit and ('%s%s' % (x[:max(0, limit - 3)], ellipsis))) \
             or x
    return trim_str(value)

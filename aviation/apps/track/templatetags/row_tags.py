from decimal import Decimal

from django import template
from django.utils.safestring import mark_safe
from django.conf import settings

register = template.Library()


@register.filter
def generate_icons(value):
    """
    Returns the value with proper delimiter icons
    """
    image = '<img src="%simg/icons/tree-view.png" width="12" height="12" '\
        'alt="">' % settings.STATIC_URL
    blank = '<img src="%simg/icons/12px_blank.png" width="12" height="12" '\
        'alt="">' % settings.STATIC_URL

    if value > 1:
        return mark_safe(blank * (value - 2) + image)
    return ""


@register.filter()
def currency(value, curr='', places=2, sep=',', dp='.',
             pos='', neg='-', trailneg=''):
    """Convert Decimal to a money formatted string.

    Parameters:

    * places:  required number of places after the decimal point
    * curr:    optional currency symbol before the sign (may be blank)
    * sep:     optional grouping separator (comma, period, space, or blank)
    * dp:      decimal point indicator (comma or period) only specify as blank
               when places is zero
    * pos:     optional sign for positive numbers: '+', space or blank
    * neg:     optional sign for negative numbers: '-', '(', space or blank
    * trailneg:optional trailing minus indicator:  '-', ')', space or blank

    >>> d = Decimal('-1234567.8901')
    >>> currency(d, curr='$')
    '-$1,234,567.89'
    >>> currency(d, places=0, sep='.', dp='', neg='', trailneg='-')
    '1.234.568-'
    >>> currency(d, curr='$', neg='(', trailneg=')')
    '($1,234,567.89)'
    >>> currency(Decimal(123456789), sep=' ')
    '123 456 789.00'
    >>> currency(Decimal('-0.02'), neg='<', trailneg='>')
    '<0.02>'

    """
    #The database can contain blank values
    if not value and value != 0:
        return ""

    try:
        value = Decimal(value)
    except ValueError:
        return ""

    q = Decimal(10) ** -places      # 2 places --> '0.01'
    sign, digits, exp = value.quantize(q).as_tuple()
    result = []
    digits = list(map(str, digits))
    build, next = result.append, digits.pop
    if sign:
        build(trailneg)
    for i in range(places):
        build(next() if digits else '0')
    build(dp)
    if not digits:
        build('0')
    i = 0
    while digits:
        build(next())
        i += 1
        if i == 3 and digits:
            i = 0
            build(sep)
    build(curr)
    build(neg if sign else pos)
    return ''.join(reversed(result))

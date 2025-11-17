from django.core import validators
from django.core.exceptions import ValidationError
from django.utils.translation import gettext


def not_zero(value):
    if value == 0:
        raise ValidationError(gettext("Value can not be 0"))


above_zero = validators.MinValueValidator(0)

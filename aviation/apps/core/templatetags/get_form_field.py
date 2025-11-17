from django import template

register = template.Library()


@register.filter
def get_form_field(form, field):
    return form[field]

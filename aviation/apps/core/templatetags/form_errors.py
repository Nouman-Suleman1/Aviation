from django import forms, template
from django.forms.formsets import BaseFormSet
from django.template.context import BaseContext

register = template.Library()


class GetFormErrorsNode(template.Node):
    def __init__(self, as_var, *args, **kwargs):
        self.as_var = as_var
        super(GetFormErrorsNode, self).__init__(*args, **kwargs)

    def render(self, context):
        keys = set()
        
        def iterate_context(context_dict):
            if isinstance(context_dict, BaseContext):
                list(map(iterate_context, context_dict))
            else:
                keys.update(list(context_dict.keys()))

        iterate_context(context)
        errors = 0
        for key in keys:
            value = context[key]
            if isinstance(value, forms.BaseForm):
                errors += len(value.errors)
            elif isinstance(value, BaseFormSet):
                for form_errors in value.errors:
                    errors += len(form_errors)
        context[self.as_var] = errors
        return ''


@register.tag
def get_form_errors(parser, token):
    """
    Check all forms and formsets on the context for errors, adding a variable
    to the context containing the total number of errors across all forms.
    
    Usage::
    
        {% get_form_errors as form_errors %}
        {% if form_errors %}<p class="warning">Please fix the error{{ form_errors|pluralize }} below.</p>{% endif %}

    """
    bits = token.split_contents()
    if len(bits) != 3 or bits[1] != 'as':
        return template.TemplateSyntaxError('Invalid tag format. Expected {%% '
                                        '%s as variable_name %%}' % bits[0])
    return GetFormErrorsNode(bits[2])

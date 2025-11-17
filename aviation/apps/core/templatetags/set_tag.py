from django import template
from django.utils.safestring import mark_safe

register = template.Library()

class SetTemplate:
    def __init__(self, nodelist, context, original, strip):
        self.nodelist = nodelist
        self.context = context
        self.original = original
        self.strip = strip

    def __unicode__(self):
        key = 'set_template_rendering'
        if not key in self.context.render_context:
            self.context.render_context[key] = set()
        rendering = self.context.render_context[key]
        if self in rendering:
            return str(self.original)
        rendering.add(self)
        try:
            output = self.nodelist.render(self.context)
        finally:
            rendering.discard(self)
        if self.strip:
            output = output.strip()
        return mark_safe(output)

    def __str__(self):
        key = 'set_template_rendering'
        if not key in self.context.render_context:
            self.context.render_context[key] = set()
        rendering = self.context.render_context[key]
        if self in rendering:
            return str(self.original)
        rendering.add(self)
        try:
            output = self.nodelist.render(self.context)
        finally:
            rendering.discard(self)
        if self.strip:
            output = output.strip()
        return mark_safe(output)

    def __bool__(self):
        return bool(str(self).strip())

class Set(template.Node):
    def __init__(self, nodelist, as_var, strip):
        self.nodelist = nodelist
        self.as_var = as_var
        self.strip = strip

    def render(self, context):
        output = SetTemplate(self.nodelist, context, context.get(self.as_var, ''), self.strip)
        context[self.as_var] = output
        return ''

@register.tag(name='set')
def tag_set(parser, token):
    bits = token.split_contents()
    tag_name = bits[0]
    as_var = bits[2]
    strip = 'no_strip' not in bits
    nodelist = parser.parse(('endset',))
    parser.delete_first_token()
    return Set(nodelist, as_var, strip)

class Render(template.Node):
    def __init__(self, nodelist, as_var, strip):
        self.nodelist = nodelist
        self.as_var = as_var
        self.strip = strip

    def render(self, context):
        output = self.nodelist.render(context)
        if not self.strip:
            output = output.strip()
        context[self.as_var] = mark_safe(output)
        return ''

@register.tag
def render(parser, token):
    bits = token.split_contents()
    tag_name = bits[0]
    as_var = bits[2]
    strip = 'no_strip' not in bits
    nodelist = parser.parse(('endrender',))
    parser.delete_first_token()
    return Render(nodelist, as_var, strip)

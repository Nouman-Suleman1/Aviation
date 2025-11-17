from django import template

from aviation.apps.notifications import models

register = template.Library()


class GetMessages(template.Node):
    """
    Get notification messages for a profile.
    """

    def __init__(self, profile_var, var_name):
        self.profile_var = template.Variable(profile_var)
        self.var_name = var_name

    def render(self, context):
        profile = self.profile_var.resolve(context)
        context[self.var_name] = models.Message.objects.for_profile(profile)
        return ''


def get_messages(parser, token):
    try:
        tag_name, _, profile_var, _, var_name = token.split_contents()
    except ValueError:
        raise template.TemplateSyntaxError(
            "{} tag requires the following format: "
            "{% get_messages <profile_var> as <var_name> %}".format(token.contents.split()[0]))
    return GetMessages(profile_var, var_name)


register.tag('get_messages', get_messages)

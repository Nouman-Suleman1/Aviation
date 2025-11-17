from django import template

register = template.Library()


from aviation.apps.companies import utils
from aviation.apps.financial.models import Account


class GetDisplayableCompanyAccountsNode(template.Node):
    """
    Get displayable financial accounts for a given Awarnys company.
    """
    def __init__(self, company, as_var='company_accounts'):
        self.company = template.Variable(company)
        self.as_var = as_var

    def render(self, context):
        company = self.company.resolve(context)

        displayable_accounts = utils.displayable_accounts(company)
        context[self.as_var] = displayable_accounts
        return ''


@register.tag
def get_displayable_accounts_for_company(parser, token):
    """
    Return displayable financial Accounts associated with company.

    Example:
        {% get_displayable_accounts_for_company company as company_accounts %}
    """
    bits = token.split_contents()
    if len(bits) != 4 or bits[2] != 'as':
        raise template.TemplateSyntaxError(
            "Expected Format: {% get_displayable_accounts_for_company"
            " company as var %}")
    return GetDisplayableCompanyAccountsNode(bits[1], as_var=bits[3])

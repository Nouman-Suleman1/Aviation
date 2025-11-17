from django import template

register = template.Library()

from aviation.apps.extservices import models as service_models


class GetServiceAccountsNode(template.Node):
    """
    Get service accounts for a given Awarnys account.
    """
    def __init__(self, account, as_var='service_accounts'):
        self.account, self.as_var = template.Variable(account), as_var

    def render(self, context):
        account = self.account.resolve(context)

        service_accounts = service_models.ServiceAccount.objects\
            .filter(account=account, active=True)
        context[self.as_var] = service_accounts
        return ''


@register.tag
def get_service_accounts_for_account(parser, token):
    """
    Lookup ServiceAccounts associated with current ClientProfile.

    Example:
        {% get_service_accounts_for_account account as service_accounts %}
    """
    bits = token.split_contents()
    if len(bits) != 4 or bits[2] != 'as':
        raise template.TemplateSyntaxError(
            "Expected Format: {% get_service_accounts_for_account account as var %}")
    return GetServiceAccountsNode(bits[1], as_var=bits[3])



class GetServiceAccountsFinancialNode(template.Node):
    """
    Get service accounts for a given client profile,
    grouped by their financial account.
    """
    def __init__(self, profile, as_var='financial_accounts'):
        self.profile, self.as_var = template.Variable(profile), as_var

    def render(self, context):
        profile = self.profile.resolve(context)

        financial_accounts = {}
        service_accounts = service_models.ServiceAccount.objects\
            .filter(profile__client=profile.client, active=True).order_by('account')
        account = None

        for sacct in service_accounts:
            if account != sacct.account:
                account = sacct.account
                financial_accounts[sacct.account.title] = [sacct]
            else:
                financial_accounts[account.title].append(sacct)
        context[self.as_var] = financial_accounts
        return ''

@register.tag
def get_service_accounts_financial_for_profile(parser, token):
    """
    Lookup ServiceAccounts associated with current ClientProfile,
    grouped by financial account.

    Example:
        {% get_service_accounts_financial_for_profile profile as financial_accounts %}
    """
    bits = token.split_contents()
    if len(bits) != 4 or bits[2] != 'as':
        raise template.TemplateSyntaxError(
            "Expected Format: {% get_service_accounts_financial_for_profile profile as var %}")
    return GetServiceAccountsFinancialNode(bits[1], as_var=bits[3])


def service_account_for_profile(account, profile):
    """
    Lookup ServiceAccount associated with Account and current
    ClientProfile.

    Used to display financial_account_number on accounts list.

    Example:
        {% with service_account=account|service_account_for_profile:profile %}
            {% if service_account %}{{service_account}}{% endif %}
        {% endwith %}
    """
    try:
        service_account = service_models.ServiceAccount.objects\
            .get(account=account, profile=profile, active=True)
        return service_account
    except:
        return None

register.filter(service_account_for_profile)

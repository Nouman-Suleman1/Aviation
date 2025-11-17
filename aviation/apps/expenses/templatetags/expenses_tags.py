from django import template

from aviation.apps.financial import models
from aviation.apps.expenses.models import Expense

register = template.Library()


class CollectionLineitemNode(template.Node):
    """
    Get the account used for a collection transaction (a bank or credit card
    type).
    """

    def __init__(self, transaction_var, var_name):
        self.transaction_var = template.Variable(transaction_var)
        self.var_name = var_name

    def render(self, context):
        transaction = self.transaction_var.resolve(context)
        types = [models.Account.BANK_TYPE, models.Account.CREDIT_CARD_TYPE]
        lineitems = list(transaction.lineitems.filter(account__account_type__in=types))
        if len(lineitems) == 1:
            context[self.var_name] = lineitems[0]
        return ''


@register.tag
def collection_lineitem(parser, token):
    try:
        var_name, transaction_var = token.split_contents()
    except ValueError:
        raise template.TemplateSyntaxError(
            "{} tag requires the following format: "
            "{% collection_lineitem <transaction_var> as <var_name> %}".format(token.contents.split()[0]))
    return CollectionLineitemNode(transaction_var, var_name)


@register.filter
def find_any_memorized(self, profile):
    """
    Returns True if any memorized expense for given client is found.
    """
    return Expense.objects.filter(created_by_id=profile.pk, memorized=True).exists()

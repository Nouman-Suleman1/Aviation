#coding: UTF-8
from optparse import make_option

from django.core.management.base import NoArgsCommand

from aviation.apps.financial import models as financial_models


class Command(NoArgsCommand):
    help = "If empty, set expense/bill line item date using "
    "transaction.date_transacted."
    option_list = NoArgsCommand.option_list + (
        make_option(
            '--save', action='store_true',
            help="Save changes to database."),
    )

    def handle_noargs(self, save, **options):
        try:
            self.set_lineitem_date(financial_models.LineItem, save)
            self.set_lineitem_date(financial_models.ProposedLineItem, save)
        except Exception:
            raise

    def set_lineitem_date(self, model, save):
        """
        Update line items associated with an expense or bill,
        which are not payment line items,
        which don't have a date set.
        """
        qs = model.objects.filter(transaction__transaction_type__in=
                                  [financial_models.Transaction.EXPENSE_TYPE,
                                   financial_models.Transaction.BILL_TYPE])\
            .exclude(account__account_type__in=
                    [financial_models.Account.BANK_TYPE,
                     financial_models.Account.CREDIT_CARD_TYPE,
                     financial_models.Account.PAYABLE_TYPE])\
            .filter(date=None)

        self.stdout.write('Found {} expense/bill line items missing date\n'
                          .format(qs.count()))

        update_count = 0
        for item in qs:
            if save:
                item.date = item.transaction.date_transacted
                item.save()
                update_count += 1

        self.stdout.write('Updated {} lineitems\n'.format(update_count))

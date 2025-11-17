#coding: UTF-8
from optparse import make_option

from django.core.management.base import NoArgsCommand

from aviation.apps.invoices.models import Invoice
from aviation.apps.financial.models import Account, LineItem


class Command(NoArgsCommand):
    help = "Restores accounts-receivable debit lineitem to sent invoices."
    option_list = NoArgsCommand.option_list + (
        make_option(
            '--save', action='store_true',
            help="Save changes to database."),
    )

    def handle_noargs(self, save, **options):
        try:
            self.restore_receivable_debit_lineitem(save)
        except Exception:
            raise


    def restore_receivable_debit_lineitem(self, save):
        """
        Fix Invoice instances missing receivable debit lineitems.
        """
        qs=(Invoice.objects
            # Invoice has been sent...
            .exclude(transaction__date_transacted__isnull=True)
            # ...and is missing a receivable account debit lineitem.
            .exclude(transaction__lineitems__account__account_type=Account.RECEIVABLE_TYPE))

        self.stdout.write('Found {} sent invoices missing receivable account debit.\n'
                          .format(qs.count()))

        update_count = 0
        for invoice in qs:
            invoice.recalculate_amount()  # for safety assigning amount below!
            debit_account = None
            collections = invoice.collections.all()
            if collections:
                collection = collections[0]
                try:
                    credit_lineitem = collection.transaction.lineitems.get(
                        account__account_type=Account.RECEIVABLE_TYPE)
                except LineItem.DoesNotExist:
                    pass
                else:
                    debit_account = credit_lineitem.account
            elif invoice.billing_from:
                receivable_accounts = (invoice.billing_from.billing_object.accounts
                                       .filter(account_type=Account.RECEIVABLE_TYPE))
                if receivable_accounts:
                    debit_account = receivable_accounts[0]

            if debit_account:
                self.stdout.write('<{}> #{} from={}  to={}\n'
                                  .format(invoice.pk, invoice.number,
                                          invoice.billing_from,
                                          invoice.billing_to))
                if save:
                    # add line item: credit the receivable account
                    invoice.transaction.lineitems.create(
                        account=debit_account,
                        amount=invoice.transaction.amount,
                    )
                    update_count += 1

        self.stdout.write('Updated {} invoices\n'.format(update_count))

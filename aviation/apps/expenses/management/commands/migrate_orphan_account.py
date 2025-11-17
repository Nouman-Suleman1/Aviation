#coding: UTF-8
from optparse import make_option

from django.core.management.base import LabelCommand

from aviation.apps.expenses.utils import ExpenseInfo
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.financial import models as financial_models


class Command(LabelCommand):
    help = "Migrate use of orphan account to owned account."
    args = '<account account ...>'
    label = 'account'
    option_list = LabelCommand.option_list + (
        make_option(
            '--save', action='store_true',
            help="Save changes to database."),
    )

    def handle_label(self, label, save, **options):
        try:
            orphan = financial_models.Account.objects.get(title=label)
            if orphan.company:
                self.stdout.write('{}---{} is not an orphan account.'.format(
                    orphan.company, orphan))
                raise
            self.update_orphan(
                orphan, financial_models.Transaction, save)
            self.update_orphan(
                orphan, financial_models.ProposedTransaction, save)
        except Exception:
            if 0:
                import pdb
                pdb.post_mortem()
            else:
                raise

    def update_orphan(self, orphan, model, save):
        qs = model.objects.filter(lineitems__account=orphan)
        i = 0
        count_list = {}
        for exp in qs:
            i += 1
            expense_info = ExpenseInfo(exp)
            items = expense_info.get_displayable_lineitems()
            # Make sure all lineitems have the same invoicee
            invoicee = items[0].invoicee
            if items.count() > 1:
                for item in items:
                    if item.invoicee != invoicee:
                        self.stdout.write(
                            '{}: <{}> {}: mismatched line item invoicees'
                            .format(i, exp.pk, exp))
                        continue
            if not invoicee:
                self.stdout.write('{}: <{}> {}: no invoicee'.format(
                    i, exp.pk, exp))
                continue

            paying_company = enterprise_models.Company.objects.get(
                name=invoicee.name)
            paying_account = financial_models.Account.objects.get(
                company=paying_company, title='Bank Account')
            payment_lineitem = expense_info.get_payment_lineitem()

            if save:
                for item in items:
                    item.invoicee = None
                    item.save()

                payment_lineitem.account = paying_account
                payment_lineitem.save()

            if paying_account not in count_list:
                count_list[paying_account] = 1
            else:
                count_list[paying_account] += 1

            self.stdout.write('{:4d}: <{:4d}> {} ${:10.2f}  {}---{}-{} <{}>'
                              .format(i, exp.pk, exp.date_transacted,
                                      exp.amount, orphan,
                                      paying_account.company,
                                      paying_account, paying_account.pk))

        self.stdout.write('\n')
        saved_records = 0
        for account, total in list(count_list.items()):
            self.stdout.write('{} {}-{}'.format(
                total, account.company, account))
            if save:
                saved_records += total

        self.stdout.write('Updated {} expenses\n'.format(saved_records))

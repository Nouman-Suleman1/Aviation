#coding: UTF-8
from optparse import make_option

from django.core.management.base import NoArgsCommand
from django.db.models import F

from aviation.apps.invoices import models as invoice_models


class Command(NoArgsCommand):
    help = "Deletes all invoices between the same party."
    option_list = NoArgsCommand.option_list + (
        make_option(
            '--save', action='store_true',
            help="Save changes to database."),
    )

    def handle_noargs(self, save, **options):
        try:
            self.remove_zero_sum_invoices(save)
        except Exception:
            raise

    def remove_zero_sum_invoices(self, save):
        """
        Invoices where billing_from is the same as billing_to are deleted.
        """
        qs = invoice_models.Invoice.objects.exclude(billing_from=None)
        qs = qs.filter(billing_from=F('billing_to'))

        self.stdout.write('Found {} invoices with identical from/to.\n'
                          .format(qs.count()))

        update_count = 0
        for invoice in qs:
            self.stdout.write('<{}> #{} from={}  to={}\n'
                              .format(invoice.pk, invoice.number,
                                      invoice.billing_from,
                                      invoice.billing_to))
            if save:
                invoice.delete()
                update_count += 1

        self.stdout.write('Deleted {} invoices\n'.format(update_count))

#coding: UTF-8
from optparse import make_option
from uuid import uuid4

from django.core.management.base import NoArgsCommand
from django.db import transaction
from django.db import IntegrityError

from aviation.apps.invoices import models as invoice_models


class Command(NoArgsCommand):
    help = "Sets .view_key attribute for all sent invoices without one."
    option_list = NoArgsCommand.option_list + (
        make_option(
            '--save', action='store_true', help="Save changes to database."),
    )

    def handle_noargs(self, save, **options):
        try:
            self.set_view_key_for_sent(save)
        except Exception:
            raise

    def set_view_key_for_sent(self, save):
        """
        Sent invoices without a view_key are given one.
        """
        qs = invoice_models.Invoice.objects\
            .exclude(transaction__date_transacted=None)\
            .filter(view_key=None)

        self.stdout.write('Found {} sent invoices missing a view key.\n'
                          .format(qs.count()))

        update_count = 0
        for invoice in qs:

            invoice_updated = False
            if not invoice.from_name and invoice.billing_from:
                invoice.from_name = invoice.billing_from.name
                invoice.remittance_email = \
                    invoice.billing_from.remittance_email
                invoice.remittance_address = \
                    invoice.billing_from.remittance_address
                invoice.remittance_instructions = \
                    invoice.billing_from.remittance_instructions
                invoice_updated = True

            if not invoice.to_name and invoice.billing_to:
                invoice.to_name = invoice.billing_to.name
                invoice.billing_email = invoice.billing_to.billing_email
                invoice.billing_address = invoice.billing_to.billing_address
                invoice_updated = True

            self.stdout.write('pk <{}> #{} sent on {}\n'.format(
                invoice.pk, invoice.number,
                invoice.transaction.date_transacted))

            if save:
                if invoice_updated:
                    invoice.save()

                while True:
                    try:
                        with transaction.atomic():
                            invoice_models.Invoice.objects.filter(pk=invoice.pk)\
                                .update(view_key=str(uuid4()))
                    except IntegrityError:
                        # view_key exists already, try again.
                        continue
                    break

                update_count += 1

        self.stdout.write('Updated {} invoices\n'.format(update_count))

"""
In order to help Administrators collect funds for sent Invoices, those
Users should receive a notification for all sent Invoices whose
date due has been reached and are not completely paid.

- Acceptance Criteria -
Given an invoice not fully paid by it's due date,
Administrators receive a directed comment that reads:

   "Invoice payment is late"

"""

from django.core.management.base import NoArgsCommand
from django.db.models import F, Q, Sum
from django.utils import timezone

from aviation.apps.client.models import Client
from aviation.apps.core.models import SystemComment
from aviation.apps.discussions import utils as discussion_utils
from aviation.apps.invoices.models import Invoice


class Command(NoArgsCommand):
    """
    Command class.
    """

    def handle_noargs(self, **kwargs):
        """
        Run the command.

        Find sent, not-fully-paid invoices whose "date due" has been
        reached. Add directed comments to administrators for these
        invoices as needed.
        """
        today = timezone.now().date()

        clients = Client.objects\
            .filter(status__in=[Client.TRIAL, Client.ACTIVE])

        for client in clients:
            invoices = Invoice.objects\
                .for_client(client)\
                .select_related('transaction')\
                .prefetch_related('billing_to', 'billing_from')\
                .annotate(amount_paid=Sum('collections__transaction__amount'))\
                .filter(
                    Q(amount_paid=None) |
                    Q(transaction__amount__gt=F('amount_paid'))
                )\
                .filter(date_due__lt=today)\
                .exclude(date_due__isnull=True)\
                .order_by('-date_due')

            if invoices:
                admins = client.profiles.with_permission('edit')

                for invoice in invoices:
                    discussion_utils.system_directed_discussion(
                        invoice,
                        SystemComment.INVOICE_PAYMENT_LATE,
                        admins[0],
                        recipients=admins)

"""
In order to help Administrators send Invoices in a timely manner, those
Users should receive a notification for all draft Invoices whose
"send on" date is within three (3) days or less.

- Acceptance Criteria -
Given an invoice not sent three (3) days or less before it's Send On date,
Administrators receive a directed comment that reads:

   "Invoice needs to be sent"

"""

import datetime

from django.core.management.base import NoArgsCommand
from django.utils import timezone

from aviation.apps.core.models import SystemComment
from aviation.apps.invoices import utils
from aviation.apps.invoices.models import Invoice
from aviation.apps.account.models import Client
from aviation.apps.discussions import utils as discussion_utils


class Command(NoArgsCommand):
    """
    Command class.
    """

    def handle_noargs(self, **kwargs):
        """
        Run the command.

        Find unsent invoices whose "send on" date is any time between
        today and three days in the future. Add directed comments to
        administrators for these invoices as needed.
        """
        today = timezone.now().date()
        notify_date = today + datetime.timedelta(3)

        clients = Client.objects\
            .filter(status__in=[Client.TRIAL, Client.ACTIVE])

        for client in clients:
            invoices = Invoice.objects\
                .for_client(client)\
                .filter(date_send__gte=today)\
                .filter(date_send__lte=notify_date)\
                .order_by('-date_send')

            if invoices:
                admins = client.profiles.with_permission('edit')

                for invoice in invoices:
                    info = utils.InvoiceInfo(invoice)
                    if not info.is_sent():
                        discussion_utils.system_directed_discussion(
                            invoice,
                            SystemComment.SEND_INVOICE,
                            admins[0],
                            recipients=admins)

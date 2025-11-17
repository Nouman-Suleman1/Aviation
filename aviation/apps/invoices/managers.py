"""
Invoice managers
"""

from django.db import models

from aviation.apps.account.models import Client, ClientProfile
from aviation.apps.utils.db import CustomQuerySetMixin


class InvoiceQuerySet(models.query.QuerySet):

    def for_client(self, client):
        """
        Limits the invoices to those belonging to a specific client.

        :param client: The :class:`~.client.models.Client` that profiles must
            belong to.
        """
        assert isinstance(client, Client)
        return self.filter(client=client)

    def most_recent_draft(self, billing_from, billing_to):
        """
        Return the most recently created draft Invoice between from and to,
        creating and returning a new Invoice if none exists. A new invoice
        should reference a new transaction with no line items.
        """
        from aviation.apps.financial.models import Transaction
        from aviation.apps.invoices.models import Invoice
        from aviation.apps.enterprise.models import BillingInfo

        assert isinstance(billing_from, BillingInfo)
        assert isinstance(billing_to, BillingInfo)

        draft_invoices = self.for_client(client=billing_from.client)\
            .filter(billing_from=billing_from)\
            .filter(billing_to=billing_to)\
            .filter(transaction__date_transacted=None)\
            .order_by('-date_created')

        if draft_invoices:
            return draft_invoices[0]

        # There were no draft invoices, so create a new invoice with a blank
        # transaction and return that.
        transaction = Transaction.objects.create(
            posted=False,
            transaction_type=Transaction.INVOICE,
        )
        return Invoice.objects.create(
            client=billing_from.client,
            billing_from=billing_from,
            billing_to=billing_to,
            transaction=transaction
        )


class InvoiceManager(CustomQuerySetMixin, models.Manager):
    """
    A manager for the Invoice model.
    """
    query_set_class = InvoiceQuerySet

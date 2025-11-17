from django.dispatch import receiver
from django.db.models.signals import pre_delete
from aviation.apps.invoices import models


@receiver(pre_delete, sender=models.ExpenseCharge)
def normalize_invoice_amount(sender, instance, **kwargs):
    """
    Deleting an expense line item cascades to :class:`ExpenseCharge`.
    Handle removing the associated Invoice lineitem and normalize the
    amount on the Invoice transaction.
    """
    invoice_transaction = instance.charge.transaction
    starting_amount = invoice_transaction.amount

    invoice_transaction.amount = starting_amount - instance.expense.amount
    invoice_transaction.save()

    return

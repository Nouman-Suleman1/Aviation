# signals.py


from django.dispatch import receiver
from django.db.models.signals import post_delete

from aviation.apps.invoices import models as invoice_models
from aviation.apps.attachmentsform.models import Attachment
from aviation.apps.core.utils import info
from aviation.apps.financial import models as financial_models


@receiver(post_delete, sender=Attachment)
def delete_attachments(sender, instance, **kwargs):
    """
    Delete the file when the object is deleted.
    """
    instance.attachment_file.storage.delete(instance.attachment_file.name)

    # when an attachment is deleted from a Transaction,
    # it also needs to be deleted from the associated Invoice Lineitem
    if isinstance(instance.attached_to, financial_models.Transaction):

        expense_info = info(instance.attached_to)
        expense_lineitems = expense_info.get_displayable_lineitems()

        for lineitem in expense_lineitems:
            try:
                expense_charge = invoice_models.ExpenseCharge.objects\
                    .get(expense=lineitem)

                try:
                    attachment = expense_charge.charge.attachments\
                        .get(attachment_file=instance.attachment_file)

                    attachment.delete()
                except Attachment.DoesNotExist:
                    pass
            except invoice_models.ExpenseCharge.DoesNotExist:
                pass

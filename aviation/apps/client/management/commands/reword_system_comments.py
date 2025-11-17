"""
Remove @username mentions from all system-generated comment text.
"""
from optparse import make_option

from django.core.management.base import NoArgsCommand

from aviation.apps.core.models import SystemComment
from aviation.apps.discussions import models as discussion_models


class Command(NoArgsCommand):
    help = "Clears mentions for system-generated bill notifications."
    option_list = NoArgsCommand.option_list + (
        make_option(
            '--save', action='store_true',
            help="Save changes to database."),
    )

    def handle_noargs(self, save, **kwargs):
        """
        Run the command.

        Find system-generated discussions related to bills.
        Clear mentions if associated bill has been paid.
        """
        queryset = discussion_models.Discussion.objects.exclude(
            system_comment=None)

        update_count = 0
        index = 1
        for discussion in queryset:
            if discussion.system_comment == SystemComment.COMPANY_PAYING_MISSING[0]:
                discussion.comment = SystemComment.COMPANY_PAYING_MISSING[1]
            elif discussion.system_comment == SystemComment.TRANSACTION_PENDING_REVIEW[0]:
                discussion.comment = SystemComment.TRANSACTION_PENDING_REVIEW[1]
            elif discussion.system_comment == SystemComment.BILL_PAYMENT_DUE[0]:
                discussion.comment = SystemComment.BILL_PAYMENT_DUE[1]
            elif discussion.system_comment == SystemComment.SEND_INVOICE[0]:
                discussion.comment = SystemComment.SEND_INVOICE[1]
            elif discussion.system_comment == SystemComment.INVOICE_PAYMENT_LATE[0]:
                discussion.comment = SystemComment.INVOICE_PAYMENT_LATE[1]

            self.stdout.write('#{} Discussion <{}>: "{}"\n'
                              .format(index, discussion.pk, discussion.comment))
            index += 1

            if save:
                discussion.save()
                update_count += 1

        self.stdout.write('Updated {} system-generated discussions\n'.format(update_count))

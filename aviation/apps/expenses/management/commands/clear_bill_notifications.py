"""
Clear "Bill payment due soon" and "Company Paying missing"
mentions for all expenses which have already been paid.
"""
from optparse import make_option

from django.core.management.base import NoArgsCommand

from aviation.apps.core.models import SystemComment
from aviation.apps.discussions import models as discussion_models
from aviation.apps.discussions import utils as discussion_utils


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
        queryset = discussion_models.Discussion.objects.filter(
            system_comment__in=[SystemComment.COMPANY_PAYING_MISSING[0],
                                SystemComment.BILL_PAYMENT_DUE[0]],
            mentions__date_cleared=None).distinct()

        update_count = 0
        index = 1
        for discussion in queryset:
            bill = discussion.attached_to
            if bill.date_paid:
                # expense (bill) has been paid, system-generated
                # discussion mentions should be cleared

                # print all mentions to be cleared for this bill
                mentions = discussion.mentions.filter(date_cleared=None)
                if discussion.system_comment == SystemComment.COMPANY_PAYING_MISSING[0]:
                    discussion_text = SystemComment.COMPANY_PAYING_MISSING[1]
                else:
                    discussion_text = SystemComment.BILL_PAYMENT_DUE[1]
                self.stdout.write('#{} Clearing mentions for bill <{}>, "{}" to {}\n'
                                  .format(index, bill.pk, discussion_text,
                                          ','.join([str(m.profile) for m in mentions])))
                index += 1

                if save:
                    discussion_utils.clear_all_mentions(discussion,
                                                        discussion.profile)
                    update_count += 1

        self.stdout.write('Updated {} bills\n'.format(update_count))

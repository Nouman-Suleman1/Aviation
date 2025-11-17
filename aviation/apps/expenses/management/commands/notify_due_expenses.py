"""
In order to help Administrators pay unpaid Expenses in a timely manner, those
Users should receive a notification for all unpaid Expenses for which payment
is due in fourteen (14) days or less.

- Acceptance Criteria -
Given an expense still unpaid fourteen (14) days or less before it's Due Date,
Administrators receive an email that reads:

    From: Awarnys <noreply@aviation.com>
    Subject: Reminder: Unpaid expense.
    Text: Due on [Due Date]: $[Amount] to [Payee]
          Due on [Due Date]: $[Amount] to [Payee]
          ...

Furthermore, each unpaid expense is given a directed comment:

   "Bill payment due soon"

The "unpaid expense" notifications will be sent once per day.
Each notification contains the entire list of newly commented unpaid expenses.
If an unpaid expense already has a "Payment due soon" comment, it is not
included in the list.
"""

import datetime

from django.core import mail
from django.core.management.base import NoArgsCommand
from django.template.loader import render_to_string
from django.utils import timezone
from django.contrib.sites.models import Site

from aviation.apps.core.models import SystemComment
from aviation.apps.expenses import models, utils
from aviation.apps.account.models import Client
from aviation.apps.discussions import utils as discussion_utils
from aviation.apps.notifications.context_managers import SwitchLanguage


class Command(NoArgsCommand):
    """
    Command class.
    """

    def handle_noargs(self, **kwargs):
        """
        Run the command.

        Find unpaid expenses whose payment is due any time prior to
        fourteen days in the future. Create directed discussions
        to admins for these expenses and send "payment due" email
        notification to administrators.
        """
        today = timezone.now().date()
        notify_date = today + datetime.timedelta(14)

        clients = Client.objects\
            .filter(status__in=[Client.TRIAL, Client.ACTIVE])

        if not clients:
            return

        # reuse a mail connection for efficiency.
        connection = mail.get_connection()
        connection.open()

        for client in clients:

            # get admins.
            admins = client.profiles.with_permission('edit')

            expenses = (models.Expense.objects
                        .for_client(client)
                        .submitted()
                        .filter(date_due__lte=notify_date)
                        .order_by('-date_created'))

            if expenses:

                flagged_expenses = []

                for expense in expenses:
                    info = utils.ExpenseInfo(expense)
                    if not info.is_paid():
                        discussion = discussion_utils\
                            .system_directed_discussion(
                                expense,
                                SystemComment.BILL_PAYMENT_DUE,
                                admins[0],
                                recipients=admins)
                        if discussion:
                            flagged_expenses.append(expense)

                if not flagged_expenses:
                    continue

                context = dict(
                    transactions=flagged_expenses,
                    base_url='https://{0}/{1}'.format(
                        Site.objects.get_current().domain, client.slug)
                )

                for admin in admins:
                    with SwitchLanguage(admin):
                        subject = render_to_string(
                            'expenses/notifications/due_expense_subject.txt',
                            context
                        ).strip('\n')
                        message = render_to_string(
                            'expenses/notifications/due_expense_message.txt',
                            context)

                        email = mail.EmailMessage(
                            subject=subject, body=message,
                            to=[admin.public['email']], connection=connection)
                        email.send()

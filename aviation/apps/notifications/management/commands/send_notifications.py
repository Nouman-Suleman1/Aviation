from django.core import mail
from django.core.management.base import NoArgsCommand
from django.db import transaction

from aviation.apps.notifications import models
from aviation.apps.notifications.mail import send_notifications


class Command(NoArgsCommand):

    def handle_noargs(self, **kwargs):
        """
        For the time being, send notifications into oblivion.
        They need to be re-thought, as they are a source of
        frustration and anger for the stakeholders
        """
        models.Message.objects.all().delete()
        return

        # Open the SMTP connection only once for efficiency.
        connection = mail.get_connection()
        connection.open()
        with transaction.autocommit():
            profiles = models.Message.objects.queue()\
                .annotate(important_count=models.models.Count('important'))\
                .order_by('important_count', 'date_created')\
                .values('profile', 'important_count')
            for data in profiles:
                send_notifications(profile=data['profile'],
                    mail_connection=connection)
        # Remember to close the SMTP connection.
        connection.close()

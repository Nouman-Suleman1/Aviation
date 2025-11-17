import datetime

from actstream import action

from django.conf import settings
from django.contrib.sites.models import Site
from django.core.management.base import NoArgsCommand
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from aviation.apps.core.dates import make_date_lookup_arg
from aviation.apps.trip.utils import TripInfo
from aviation.apps.track import models


class Command(NoArgsCommand):
    """
    Find trip legs scheduled to arrive today.
    Send an email message to the leg pilot(s) reminding
    them to enter flight details for the leg.
    """

    def handle_noargs(self, **kwargs):
        """
        Handle processing the task.
        """
        today_start = make_date_lookup_arg(timezone.now())
        today_end = make_date_lookup_arg(
            today_start + datetime.timedelta(days=1))

        leg_category = models.Category.objects.get(slug='leg')

        legs = models.TrackedObject.objects\
            .filter(category=leg_category)\
            .filter(end_date__gte=today_start)\
            .filter(end_date__lt=today_end)

        for leg in legs:

            trip = leg.parent

            pilots = leg.pilots.all()

            # email the pilots and send action.
            if pilots:
                action.send(
                    pilots[0],
                    verb=_('Flight details missing for leg: '
                        '%(start_loc)s > %(end_loc)s') % {
                        'start_loc': leg.start_location.short_name(),
                        'end_loc': leg.end_location.short_name()
                    },
                    action_object=trip)

                subject = render_to_string('trip/messages/leg_subject.txt', {
                    'start_location': leg.start_location.short_name(),
                    'end_location': leg.end_location.short_name()
                })

                message = render_to_string('trip/messages/complete_leg_email.txt', {
                    'start_location': leg.start_location.short_name(),
                    'end_location': leg.end_location.short_name(),
                    'url': 'http://{0}/{1}{2}'.format(
                        Site.objects.get_current().domain,
                        trip.client.slug,
                        TripInfo(trip).edit_url())
                })

                send_mail(
                    subject=subject.strip(),
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[pilots[0].email]
                )

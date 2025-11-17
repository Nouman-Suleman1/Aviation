"""
In order to facilitate Review of a Trip, Admins should be reminded
to review a Trip after it is chronologically complete.

Acceptance Criteria
Immediately after a Trip is chronologically complete (that is,
the arrival date of the last Leg has passed) an item is added
to that Trip's History:

    Awarnys flagged this trip "Pending review"

Finally, all administrators receive an email:

From: Awarnys <noreply@aviation.com>
Subject: A recently concluded trip is ready for review.
Text:

This is a friendly reminder to review [a trip that recently concluded]. To
complete the review, sign in to Awarnys, look over the trip information, and
remove the "Pending review" flag.
"""

import datetime

from actstream import action

from django.core.management.base import NoArgsCommand
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from aviation.apps.account.models import ClientProfile
from aviation.apps.notifications.models import Message
from aviation.apps.trip.utils import TripInfo
from aviation.apps.track import models
from aviation.apps.core.dates import make_date_lookup_arg


class Command(NoArgsCommand):
    """
    Flag completed trip.
    """

    def handle_noargs(self, **kwargs):
        """
        Run the task.

        Find trips that ended yesterday.

        So if today is September 17, 2012, we want to find trips which
        ended on or after Sept 16 at 00:00 and before Sept 17 at 00:00.
        """

        # Get trips that concluded yesterday.
        today = make_date_lookup_arg(timezone.now())
        yesterday = today - datetime.timedelta(days=1)

        trips = models.TrackedObject.objects\
            .filter(category__slug='trip')\
            .filter(end_date__gte=yesterday)\
            .filter(end_date__lt=today)

        for trip in trips:
            client = trip.client
            owner = ClientProfile.objects.get(user=client.owner, client=client)

            # we need someone to be the person to provide the action. Why not
            # the client owner.
            action.send(
                owner,
                verb=_('pending-review'),
                action_object=trip)

            admins = ClientProfile.objects.for_client(
                client, permission='edit')

            for person in admins:
                # Send these messages in the notifications queue
                trip_info = TripInfo(trip)
                Message.objects.create(
                    profile=person,
                    text=_('This is a friendly reminder to review '
                        '%(trip_name)s. To complete the review, sign '
                        'in to Awarnys and look over the trip information.') %
                            {'trip_name': str(trip_info)},
                    url=trip_info.detail_url())

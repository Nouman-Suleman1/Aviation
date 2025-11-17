from django.core.management.base import NoArgsCommand

from aviation.apps.track.models import TrackedObject, Category


class Command(NoArgsCommand):
    help = 'Creates trip codes for all existing trips'

    def handle_noargs(self, **kwargs):
        # assuming "tips" are always category id 1
        trips = TrackedObject.objects.filter(category_id=1).all()
        for trip in trips:
            trip.code = trip.format_legs_and_compile_trip_code()
            trip.save()



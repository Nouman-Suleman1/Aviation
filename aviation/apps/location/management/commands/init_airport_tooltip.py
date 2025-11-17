from django.core.management.base import NoArgsCommand
from aviation.apps.location import models, utils


class Command(NoArgsCommand):
    help = 'Creates tooltip for existing location records'

    def handle_noargs(self, **kwargs):
        locations = models.Location.objects.all()
        for location in locations:
            type(location)
            location.tooltip = utils.process_location_value(location)
            location.save()

from django.apps import AppConfig

class TripConfig(AppConfig):
    name = 'aviation.apps.trip'

    def ready(self):
        from aviation.apps.core.utils import info
        from aviation.apps.trip import utils

        info.register(utils.TripInfo)
        info.register(utils.LegInfo)

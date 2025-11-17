from django.apps import AppConfig

class VehiclesConfig(AppConfig):
    name = 'aviation.apps.vehicles'

    def ready(self):
        from aviation.apps.core.utils import info
        from aviation.apps.vehicles import utils

        info.register(utils.AircraftInfo)

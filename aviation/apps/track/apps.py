from django.apps import AppConfig

class TrackConfig(AppConfig):
    name = 'aviation.apps.track'

    def ready(self):
        from aviation.apps.core.utils import info
        from aviation.apps.vehicles import utils
        info.register(utils.AircraftInfo)

        from actstream import registry
        registry.register(self.get_model('TrackedObject'))

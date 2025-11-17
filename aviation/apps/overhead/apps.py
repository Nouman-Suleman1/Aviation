from django.apps import AppConfig

class OverheadConfig(AppConfig):
    name = 'aviation.apps.overhead'

    def ready(self):
        from aviation.apps.core.utils import info
        from aviation.apps.overhead import utils

        info.register(utils.OverheadInfo)

from django.apps import AppConfig

class FinancialConfig(AppConfig):
    name = 'aviation.apps.financial'

    def ready(self):
        from aviation.apps.core.utils import info
        from aviation.apps.financial import utils

        info.register(utils.AccountInfo)

        from actstream import registry
        registry.register(self.get_model('Transaction'))

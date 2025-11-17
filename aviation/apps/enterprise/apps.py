from django.apps import AppConfig

class EnterpriseConfig(AppConfig):
    name = 'aviation.apps.enterprise'

    def ready(self):
        from aviation.apps.enterprise import utils
        from aviation.apps.core.utils import info
        info.register(utils.BillingInfoInfo)

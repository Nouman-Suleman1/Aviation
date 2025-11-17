from django.apps import AppConfig

class AccountConfig(AppConfig):
    name = 'aviation.apps.account'

    def ready(self):
        from actstream import registry
        registry.register(self.get_model('ClientProfile'))
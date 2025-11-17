from django.apps import AppConfig

class InvoicesConfig(AppConfig):
    name = 'aviation.apps.invoices'

    def ready(self):
        from aviation.apps.core.utils import info
        from aviation.apps.invoices import utils

        info.register(utils.InvoiceInfo)
        info.register(utils.ExpenseChargeInfo)
        info.register(utils.UsageChargeInfo)

        from actstream import registry
        registry.register(self.get_model('Invoice'))

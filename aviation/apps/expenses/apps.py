from django.apps import AppConfig

class ExpensesConfig(AppConfig):
    name = 'aviation.apps.expenses'

    def ready(self):
        from aviation.apps.expenses import utils
        from aviation.apps.core.utils import info

        info.register(utils.ExpenseInfo)

        from actstream import registry
        registry.register(self.get_model('Expense'))

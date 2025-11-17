from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from aviation.apps.financial.models import Account


class ExpenseIncomeCategory(Account):
    """ This proxy model gets around the fact that we've registered
        the financial.Account model twice."""
    class Meta:
        proxy = True
        verbose_name = _('ExpenseIncomeCategory')
        verbose_name_plural = _('ExpenseIncomeCategories')


class ExpenseIncomeCategoryAdmin(admin.ModelAdmin):
    model = Account

    def queryset(self, request):
        qs = super(ExpenseIncomeCategoryAdmin, self).queryset(request)
        return qs.filter(company__isnull=True)


admin.site.register(ExpenseIncomeCategory, ExpenseIncomeCategoryAdmin)

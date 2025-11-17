from django.contrib import admin
from django.utils.translation import gettext_lazy as _

import aviation.apps.financial.models as financial


class LineItemInline(admin.StackedInline):
    model = financial.LineItem


class TransactionAdmin(admin.ModelAdmin):
    inlines = [
        LineItemInline,
    ]


class AccountTypeListFilter(admin.SimpleListFilter):
    """
    Restrict the account type filter to all except Income and Expense.
    """
    title = _('account type')
    parameter_name = 'account_type'

    def lookups(self, request, model_admin):
        return [(key, val) for key, val in financial.Account.ACCOUNT_TYPES
                if key not in [financial.Account.INCOME_TYPE,
                               financial.Account.EXPENSE_TYPE]]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(account_type=self.value())
        return queryset


class AccountAdmin(admin.ModelAdmin):
    model = financial.Account
    list_display = ('title', 'account_type', 'company', 'client',
                    'active')
    list_filter = (
        (AccountTypeListFilter),
        ('client'),
        ('company'),
        ('active'),
    )

    def queryset(self, request):
        qs = super(AccountAdmin, self).queryset(request)
        # work only with asset, liability and equity
        return qs.exclude(
            account_type__in=[financial.Account.INCOME_TYPE,
                              financial.Account.EXPENSE_TYPE],
        )


admin.site.register(financial.Transaction, TransactionAdmin)
admin.site.register(financial.LineItem)
admin.site.register(financial.Account, AccountAdmin)



from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Expense
from aviation.apps.track.templatetags.row_tags import currency


class ExternalServiceOriginListFilter(admin.SimpleListFilter):
    """
    Restrict the transactions to just those originating from external service.
    """
    title = _('expense origin')
    parameter_name = 'external_service'

    def lookups(self, request, model_admin):
        return [('yes', 'Service'),
                ('no', 'User')]

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == 'yes':
                return queryset.exclude(external_id=None)
            else:
                return queryset.filter(external_id=None)
        return queryset

def expense_amount(obj):
    return currency(obj.amount)
expense_amount.short_description = 'Amount'

def expense_draft(obj):
    return not obj.is_posted
expense_draft.short_description = 'Draft'
expense_draft.admin_order_field = 'transaction__posted'
expense_draft.boolean = True

def expense_id(obj):
    return

class ExpenseAdmin(admin.ModelAdmin):
    model = Expense
    list_display = ('id', 'payee', expense_amount, 'date_created', expense_draft)
    list_display_links = ('payee', 'id')
    list_filter = (
        (ExternalServiceOriginListFilter),
        ('client'),
    )


admin.site.register(Expense, ExpenseAdmin)

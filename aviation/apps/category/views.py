from django import http
from django.urls import reverse_lazy
from django.template.loader import render_to_string
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.decorators import method_decorator
from aviation.apps.account import views as core_views
from aviation.apps.category.forms import CategoryForm
from aviation.apps.financial import utils as financial_utils
from aviation.apps.financial.models import Account
from aviation.apps.utils.utils import is_ajax
from aviation.apps.account.decorators import check_client_only, client_permission_required

def get_queryset(request):
    qs = Account.objects.filter(company=None).filter(client=request.awarnys_client)
    qs = qs.extra(select={'lower_title': 'lower("financial_account"."title")'}).order_by('lower_title')
    return qs

def get_list_context(queryset):
    ctx = {}
    ctx['income'] = queryset.filter(account_type=Account.INCOME_TYPE).with_depth()
    ctx['expense'] = queryset.filter(account_type=Account.EXPENSE_TYPE).with_depth()
    return ctx

@check_client_only
@client_permission_required('edit')
def category_list(request):
    queryset = get_queryset(request)
    context = get_list_context(queryset)
    context['categories'] = queryset
    return render(request, 'category/category_list.html', context)

@check_client_only
@client_permission_required('edit')
def category_edit(request, pk=None):
    if pk:
        category = get_object_or_404(Account, pk=pk)
        if not request.user.has_perm('edit', category):
            return http.HttpResponseForbidden()
    else:
        category = None

    if request.method == 'POST':
        form = CategoryForm(data=request.POST, instance=category, client=request.awarnys_client)
        if form.is_valid():
            form.save()
            if is_ajax(request):
                all_categories = get_queryset(request)
                context = get_list_context(all_categories)
                context.update({'categories': all_categories})
                html = render_to_string('category/includes/category_list_snippet.html', context, request=request)
                return http.JsonResponse({'success': True, 'details': {'html': html}})
            return redirect('category-list')
        else:
            if is_ajax(request):
                return http.JsonResponse({'success': False, 'details': {'form_errors': form.errors}})
    else:
        form = CategoryForm(instance=category, client=request.awarnys_client)

    parent_categories = form.fields['parent'].queryset
    context = {
        'form': form,
        'category': category,
        'allowed_categories': financial_utils.get_categories(request.awarnys_client, parent_categories),
    }
    if not is_ajax(request):
        return render(request, 'category/category_form_standalone.html', context)
    return render(request, 'category/category_form.html', context)

@check_client_only
@client_permission_required('edit')
def category_delete(request, pk):
    category = get_object_or_404(Account, pk=pk)
    if not category.can_delete or not request.user.has_perm('delete', category):
        return http.HttpResponseForbidden()
    category.delete()
    if is_ajax(request):
        all_categories = get_queryset(request)
        context = get_list_context(all_categories)
        context.update({'categories': all_categories})
        html = render_to_string('category/includes/category_list_snippet.html', context, request=request)
        return http.JsonResponse({'success': True, 'details': {'html': html}})
    return redirect('category-list')

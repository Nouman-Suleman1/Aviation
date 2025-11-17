from django.http import Http404,JsonResponse
from django.urls import reverse
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from aviation.apps.account.decorators import client_permission_required
from actstream import action

from aviation.apps.expenses import models as expense_models
from aviation.apps.payees.forms import RenameForm
from aviation.apps.utils.utils import is_ajax

def get_payee_queryset(request):
    """
    Limit the queryset to those the current profile can see.
    Filter the queryset if a search term is provided, otherwise
    return an empty QuerySet.
    """
    term = request.GET.get('q', '').replace(',', '')
    if not term:
        return expense_models.Payee.objects.none()
    
    return (expense_models.Payee.objects
            .for_client(request.awarnys_client)
            .filter(name__icontains=term)
            .extra(select={'lower_name': 'lower(name)'})
            .order_by('lower_name'))


@client_permission_required('edit')
@require_GET
def list_payees(request):
    """
    Display payee list based on `q` querystring search term.
    If no search is specified, display an empty list.
    """
    queryset = get_payee_queryset(request)

    context = {
        'payees': queryset,
        'search_executed': True,
        'search_term': request.GET.get('q', '')
    }

    if is_ajax(request):
        return render(request, 'payees/includes/list.html', context)
    
    return render(request, 'payees/rename.html', context)


@client_permission_required('edit')
def rename_payee(request):
    """
    Management view to rename a list of payees based on ajax post.
    """
    form = RenameForm(request.POST, client=request.awarnys_client)
    if form.is_valid():
        old_payees = form.cleaned_data['payees']
        old_payee_names = list(old_payees.values_list('name', flat=True))
        new_name = form.cleaned_data['name']

        old_payees.delete()

        expense_models.Payee.objects.get_or_create(
            name=new_name,
            client=request.awarnys_client
        )

        rename_expenses = (expense_models.Expense.objects
                           .for_client(request.awarnys_client)
                           .filter(payee__in=old_payee_names))
        for expense in rename_expenses:
            old_payee = expense.payee
            expense.payee = new_name
            expense.save()
            action.send(
                request.user_profile, verb='update',
                action_object=expense,
                data={'changes': [{'name': 'Payee', 'old_value': old_payee, 'new_value': new_name}]}
            )

        # Returning JSON response if it's an AJAX request
        if request.POST and is_ajax(request):
            json_details = get_json_details(new_name)
            return JsonResponse(json_details)

        # Redirect to the success URL with new payee name
        return redirect(f"{reverse('payee-rename')}?q={new_name}")

    context = {
        'form': form,
        'payees': get_payee_queryset(request), 
    }
    return render(request, 'payees/rename.html', context)

def get_json_details(new_name):
    return {'name': new_name}
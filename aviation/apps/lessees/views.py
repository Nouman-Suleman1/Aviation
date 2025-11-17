from django.urls import reverse_lazy
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from aviation.apps.account.decorators import check_client_only, client_permission_required
from aviation.apps.enterprise.models import BillingInfo
from aviation.apps.lessees.forms import ExternalLesseeForm
from aviation.apps.utils.utils import is_ajax


def get_external_lessees_queryset(client):
    """
    Get queryset limited to the current client and external lessees only.
    """
    return BillingInfo.objects.for_client(client).external_only()


def get_ordered_lessees_queryset(client):
    """
    Get queryset limited to the current client and ordered by name case-insensitive.
    """
    return (
        BillingInfo.objects.for_client(client)
        .external_only()
        .extra(select={'lower_name': 'lower("invoices_billinginfo"."name")'})
        .order_by('lower_name')
    )


@check_client_only
@client_permission_required('edit')
def lessee_list(request):
    """
    Management view to display a list of lessees.
    """
    queryset = get_ordered_lessees_queryset(request.awarnys_client)
    return render(request, 'lessees/lessee_list.html', {'object_list': queryset})


@check_client_only
@client_permission_required('edit')
def edit_lessee(request, pk=None):
    instance = get_object_or_404(BillingInfo, pk=pk) if pk else None

    if request.method == "POST":
        form = ExternalLesseeForm(data=request.POST, instance=instance, client=request.awarnys_client)
        if form.is_valid():
            instance = form.save()
            if is_ajax(request):
                return JsonResponse({
                    'success': True,
                    'details': {
                        'pk': instance.pk,
                        'name': instance.name,
                        'email': instance.billing_email,
                        'address': instance.billing_address,
                        'active': True,
                        'url': f'/{request.awarnys_client.slug}/lessee/{instance.pk}/edit/'
                    }
                })
            return redirect(reverse_lazy('lessee-list'))
        elif is_ajax(request):
            return JsonResponse({'success': False, 'details': {'form_errors': form.errors}})
    else:
        form = ExternalLesseeForm(instance=instance, client=request.awarnys_client)

    return render(request, 'lessees/lessee_form.html', {'form': form, 'lessee': instance})

@check_client_only
@client_permission_required('edit')
def delete_lessee(request, pk):
    """
    Management view to delete an external lessee.
    """
    instance = get_object_or_404(BillingInfo, pk=pk)

    if request.method == "POST":
        instance.delete()
        if request.is_ajax():
            return JsonResponse({
                'success': True,
                'details': {
                    'pk': pk
                }
            })
        return redirect('lessee-list')

    return render(request, 'lessees/lessee_delete.html', {'object': instance})


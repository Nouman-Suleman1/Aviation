from django import http
from django.urls import reverse,reverse_lazy
from django.shortcuts import render,redirect,get_object_or_404
from django.db.models import Q
from django.http import HttpResponseRedirect,Http404,JsonResponse
from django.http import HttpResponseForbidden
from django.contrib import messages
from django.utils.translation import gettext
# from jsonit.views import AJAXMixin,AJAXFormMixin
from aviation.apps.track.models import TrackedObject,Category
from aviation.apps.overhead import forms
from aviation.apps.track.views.tracked import TrackedDetailView
from aviation.apps.account import views as core_views
from aviation.apps.track.forms import FilterForm
from . import forms
from django.views.decorators.http import require_http_methods
from django.template.response import TemplateResponse
from aviation.apps.account.utils import get_profile_permissions


def overhead_list_view(request):
    """
    This view displays a list of overhead the user can see.
    """
    form = FilterForm(request.GET)
    queryset = TrackedObject.objects.for_client(request.user_profile.client).filter(parent=None, category__slug='overhead')
    if form.is_valid():
        data = form.cleaned_data

        search = data.get('search', None)
        if search:
            queryset = queryset.filter(Q(title__icontains=search) |
                                       Q(description__icontains=search) |
                                       Q(tail_number__icontains=search) |
                                       Q(serial_number__icontains=search))

        category = data.get('category', None)
        if category:
            queryset = queryset.filter(category__in=category)

        location = data.get('location', None)
        if location:
            queryset = queryset.filter(Q(location__icontains=location) |
                                       Q(start_location__icontains=location) |
                                       Q(end_location__icontains=location))

        profile = data.get('pilots', None)
        if profile:
            queryset = queryset.filter(pilots__in=profile)

        profile = data.get('passengers', None)
        if profile:
            queryset = queryset.filter(passengers__in=profile)

        non_client_passengers = data.get('non_client_passengers', None)
        if non_client_passengers:
            queryset = queryset.filter(non_client_passengers__icontains=non_client_passengers)

        date_type = data.get('date_type', None)
        if date_type:
            field = {'added': 'date_added',
                     'purchase': 'date_purchased',
                     'sale': 'date_sold',
                     'start': 'start_date',
                     'end': 'end_date'}[date_type]

            start = data.get('date_range_start', None)
            if start:
                queryset = queryset.filter(**{'%s__gte' % field: start})

            end = data.get('date_range_end', None)
            if end:
                queryset = queryset.filter(**{'%s__lte' % field: end})

    active_overhead = []
    inactive_overhead = []
    for overhead in queryset:
        if overhead.active:
            active_overhead.append(overhead)
        else:
            inactive_overhead.append(overhead)

    context = {
        'form': form,
        'overhead_list': queryset,
        'active_overhead': active_overhead,
        'inactive_overhead': inactive_overhead,
        'categories': request.user_profile.client.category_group.categories.all(),
    }
    return render(request, 'overhead/list.html', context)


def overhead_edit(request, pk=None, category_slug=None):
    """
    Add/edit view for overhead (Functional-Based).
    """
    overhead = None
    if pk:
        overhead = TrackedObject.objects.filter(pk=pk).first()
        if not overhead and not has_edit_permission(request):  # Permission check
            messages.error(request, gettext("You are not allowed to create this tracked item."))
            return HttpResponseRedirect(reverse('dashboard-dashboard'))

    category_slug = category_slug or 'overhead'
    category = Category.objects.get(slug=category_slug)

    client = request.awarnys_client

    if request.method == 'POST':
        form = forms.OverheadForm(request, request.POST, instance=overhead, client=client)
        
        if form.is_valid():
            if form.cleaned_data.get('delete', False):
                if overhead:
                    overhead.delete()
                return redirect('overhead-list')
            
            overhead = form.save()
            return redirect(reverse('overhead-detail', kwargs={'pk': overhead.pk}))
    else:
        form = forms.OverheadForm(request, instance=overhead, client=client)

    context = {
        'form': form,
        'overhead': overhead,
    }

    return render(request, 'overhead/form.html', context)


def has_edit_permission(request):
    return request.user.has_perm('edit') or request.user.has_perm('create')


def overhead_detail(request, pk, category_slug='overhead'):
    """
    Functional-based view for overhead detail.
    """
    queryset = TrackedObject.objects.for_client(request.awarnys_client)
    overhead = get_object_or_404(queryset, pk=pk)

    if not request.user.has_perm('view', overhead):
        return HttpResponseForbidden("You do not have permission to view this item.")

    context = {
        'tracked': overhead, 
        'category': Category.objects.get(slug=category_slug),
    }

    return render(request, 'overhead/detail.html', context)


def check_permission(request, obj, permission):
    """
    Check if the user has the required permission for the object.
    """
    if obj:
        return request.user.has_perm(permission, obj)
    
    client_perm = get_profile_permissions(request.user_profile, permission)
    return client_perm


@require_http_methods(["GET", "POST"])
def overhead_delete(request, pk):
    tracked_object = get_object_or_404(
        TrackedObject.objects.for_client(request.user_profile.client)
        .filter(parent=None, category__slug='overhead'),
        pk=pk
    )

    if not request.user.has_perm('delete', tracked_object):
        raise Http404("You do not have permission to delete this overhead.")
    
    if request.method == 'GET':
        return render(request, 'overhead/delete.html', {
            'object': tracked_object,
            'current_url': request.path
        })
    elif request.method == 'POST':
        tracked_object.delete()
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'redirect_url': reverse('overhead-list')})
        else:
            return redirect('overhead-list')
    
    







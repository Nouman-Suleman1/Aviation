from django import http
from django.contrib import messages
from django.urls import reverse
from django.shortcuts import redirect

from aviation.apps.vehicles import forms
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.track.models import TrackedObject
from aviation.apps.track.views.base import TrackedObjectEditView, tracked_object_edit
from aviation.apps.track.decorators import bail_handler
from aviation.apps.account.decorators import check_client_only
from django.shortcuts import render, get_object_or_404
from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404, JsonResponse


def aircraft_list(request):
    """
    Displays a list of aircraft the user can see.
    """
    aircraft_list = TrackedObject.objects.for_client(request.user_profile.client)\
        .filter(parent=None)\
        .filter(category__slug='aircraft')\
        .order_by('make')

    active_aircraft = []
    inactive_aircraft = []
    for aircraft in aircraft_list:
        if aircraft.active:
            active_aircraft.append(aircraft)
        else:
            inactive_aircraft.append(aircraft)

    context = {
        'aircraft_list': aircraft_list,
        'active_aircraft': active_aircraft,
        'inactive_aircraft': inactive_aircraft,
    }

    return render(request, 'vehicles/aircraft_list.html', context)

class AircraftEdit(TrackedObjectEditView):
    """
    Add/edit view for aircraft.
    """
    template_name = 'vehicles/aircraft_form.html'
    form_class = forms.AircraftForm
    category_slug = 'aircraft'
    context_object_name = 'aircraft'

    def get_form(self, *args, **kwargs):
        form = super(AircraftEdit, self).get_form(*args, **kwargs)

        # if this is a private service plan (no invoicing) then don't
        # show the owner select widget, change it to a hidden field and
        # set the value to the company created at signup.
        if not self.request.awarnys_service_level.has_invoicing:
            owner = enterprise_models.Company.objects.active_for_client(self.request.user_profile.client)
            from django.forms import widgets
            form.fields['owner'].widget = widgets.HiddenInput()
            form.initial['owner'] = owner[0].pk

        if self.object:
            # Update the current attachment info
            form.initial['all_filenames'] = ','.join(
                i.filename for i in self.object.attachments.all())
        return form

    def get_form_kwargs(self, *args, **kwargs):
        kwargs = super(AircraftEdit, self).get_form_kwargs(*args, **kwargs)
        # Request is used by AttachmentsFormMixin
        kwargs['request'] = self.request
        return kwargs

    def get_success_url(self):
        return reverse('aircraft-detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        """
        Check if this aircraft should be deleted.
        """
        if form.cleaned_data.get('delete', False):
            self.object.delete()
            return redirect('aircraft-list')

        return super(AircraftEdit, self).form_valid(form)
    
@bail_handler
@check_client_only
def aircraft_edit(request, pk=None):
    """
    Specialized FBV for adding/editing Aircraft.
    """
    template_name='vehicles/aircraft_form.html'
    request, template_name, context = tracked_object_edit(
        request=request,
        category_slug='aircraft',
        pk=pk,
        form_class=forms.AircraftForm,
        template_name=template_name,
        context_object_name='aircraft',
    )

    if 'redirect_url' in context:
        # Handle redirection
        return redirect(context['redirect_url'])

    # Aircraft-specific adjustments
    if request.method == 'GET':
        form = context['form']
        obj = context['aircraft']
        if obj:
            form.initial['all_filenames'] = (
                ','.join(attachment.filename for attachment in obj.attachments.all()) if obj else ''
            )
        if not request.awarnys_service_level.has_invoicing:
            owner = enterprise_models.Company.objects.active_for_client(request.user_profile.client)
            from django.forms import widgets
            form.fields['owner'].widget = widgets.HiddenInput()
            form.initial['owner'] = owner[0].pk
        context['form'] = form


    return render(request, template_name, context)

def aircraft_detail(request, pk, **kwargs):
    category_slug = kwargs.get('category_slug', 'aircraft')  # Default to 'aircraft' if not provided
    tracked_object = get_object_or_404(TrackedObject.objects.for_client(request.awarnys_client), pk=pk)
    
    context = {
        'tracked': tracked_object,
        'attachments': tracked_object.attachments.all(),
        'category_slug': category_slug,
    }

    return render(request, 'vehicles/aircraft_detail.html', context)

def aircraft_delete(request, pk):

    tracked_object = get_object_or_404(
        TrackedObject.objects.for_client(request.user_profile.client)
        .filter(parent=None, category__slug='aircraft'),
        pk=pk
    )

    if not request.user.has_perm('delete', tracked_object):
        raise Http404("You do not have permission to delete this aircraft.")

    if request.method == 'GET':
        return render(request, 'vehicles/delete.html', {
            'object': tracked_object,
            'current_url': request.path
        })

    elif request.method == 'POST':
        tracked_object.delete()

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'redirect_url': reverse('aircraft-list')})
        else:
            return redirect('aircraft-list')
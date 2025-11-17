from django import http
from django.contrib import messages
from django.urls import reverse
from django.utils.translation import gettext

from aviation.apps.account.views import ObjPermissionMixin
from aviation.apps.account.decorators import get_object_with_permission
from aviation.apps.track import forms
from aviation.apps.track import models as core_models
from aviation.apps.track.exceptions import Bail
from aviation.apps.utils.generic_views import AddOrEditView


class BailMixin(object):

    def dispatch(self, request, *args, **kwargs):
        try:
            return super(BailMixin, self).dispatch(request=request,
                                                   *args, **kwargs)
        except Bail as e:
            if e.msg:
                messages.error(request, e.msg)
            return http.HttpResponseRedirect(e.url)


class TrackedObjectMixin(ObjPermissionMixin):
    """
    A mixin for tracked object CRUD views.
    """
    model = core_models.TrackedObject

    def get_queryset(self):
        """
        Limit the queryset to those the current profile can see.
        """
        category = core_models.Category.objects.get(slug=self.category_slug)
        queryset = (core_models.TrackedObject.objects
                    .for_client(self.request.awarnys_client)
                    .filter(category=category)
                    )
        return queryset


class TrackedObjectEditView(TrackedObjectMixin, BailMixin, AddOrEditView):
    """
    Add or edit view for tracked objects.

    The final view needs to provide the following additional attributes:

    * template_name
    * category_slug

    It should also provide a ``success_url`` attribute (or override the
    ``get_success_url`` method).
    """
    permission = 'edit'
    create_permission = 'edit'
    form_class = forms.TrackedObjectForm

    def get_object(self, *args, **kwargs):
        if hasattr(self, 'object'):
            return self.object
        obj = super(TrackedObjectEditView, self).get_object(*args, **kwargs)
        if not obj and not self.check_permission(
                specific_permission=self.create_permission):
            raise Bail(reverse('dashboard-dashboard'), gettext("You are not allowed to "
                "create this tracked item."))
        return obj

    def get_form_kwargs(self, *args, **kwargs):
        kwargs = super(TrackedObjectEditView, self).get_form_kwargs(*args,
            **kwargs)
        kwargs['client'] = self.request.awarnys_client
        kwargs['category'] = core_models.Category.objects\
            .get(slug=self.category_slug)
        return kwargs
    

def get_tracked_object_queryset(request, category_slug):
    category = core_models.Category.objects.get(slug=category_slug)
    return core_models.TrackedObject.objects.for_client(request.awarnys_client).filter(category=category)

def tracked_object_edit(
    request, 
    category_slug, 
    pk=None, 
    form_class=None, 
    template_name=None, 
    permission='edit', 
    create_permission='edit', 
    context_object_name='object'
):
    obj = None
    if pk:
        obj = get_object_with_permission(
            lambda req: get_tracked_object_queryset(req, category_slug).get(pk=pk),
            permission
        )(request)

    # Prepare form kwargs
    form_kwargs = {
        'client': request.awarnys_client,
        'category': core_models.Category.objects.get(slug=category_slug),
        'request': request,
    }

    if request.method == 'GET':
        form = form_class(instance=obj, **form_kwargs)
        context = {context_object_name: obj, 'form': form}
        return request, template_name, context

    elif request.method == 'POST':
        form = form_class(data=request.POST, instance=obj, **form_kwargs)
        if form.is_valid():
            if form.cleaned_data.get('delete', False):
                obj.delete()
                return request, None, {'redirect_url': f"{context_object_name}-list"}

            obj = form.save()
            return request, None, {'redirect_url': reverse(f"{context_object_name}-detail", kwargs={'pk': obj.pk})}

        context = {context_object_name: obj, 'form': form}
        return request, template_name, context

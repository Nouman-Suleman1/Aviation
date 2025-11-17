from django import http
from django.contrib import messages
from django.urls import reverse
from django.db.models import Q
from django.utils.translation import gettext as _
# pylint: disable=E1102
from django.views import generic

from aviation.apps.account import views as core_views
from aviation.apps.core.utils import Info
from aviation.apps.utils.forms import get_form_kwargs
from aviation.apps.track import forms
from aviation.apps.track.models import TrackedObject, Category
from aviation.apps.track.views.base import BailMixin, Bail


class TrackedListView(core_views.ClientOnlyMixin, generic.ListView):
    '''
    Show a list of all tracked objects that the profile has permission
    to view.
    '''
    template_name = 'track/tracked/list.html'
    context_object_name = 'tracked_list'

    def dispatch(self, request, *args, **kwargs):
        self.form = forms.FilterForm(request.GET)
        return super(TrackedListView, self).dispatch(request, *args, **kwargs)

    def get_queryset(self):
        """
        Get the queryset of Accounts for this view.
        """
        queryset = (TrackedObject.objects
                    .for_client(self.request.awarnys_client)
                    .filter(parent=None)
                    .order_by('-active', 'title')
                    )

        if self.form.is_valid():
            data = self.form.cleaned_data
        else:
            return queryset

        filter_list = []
        search = data.get('search', None)
        if search:
            queryset = queryset.filter(Q(title__icontains=search) |
                                       Q(description__icontains=search) |
                                       Q(tail_number__icontains=search) |
                                       Q(serial_number__icontains=search))
            filter_list.append('Text field contains "%s"' % search)

        category = data.get('category', None)
        if category:
            queryset = queryset.filter(category__in=category)
            filter_list.append('Category = %s' %
                               " OR ".join([str(c) for c in category]))

        location = data.get('location', None)
        if location:
            queryset = queryset.filter(Q(location__icontains=location) |
                                       Q(start_location__icontains=location) |
                                       Q(end_location__icontains=location))
            filter_list.append('Location field contains "%s"' % location)

        profile = data.get('pilots', None)
        if profile:
            queryset = queryset.filter(pilots__in=profile)
            filter_list.append('Pilot = %s' %
                               " OR ".join([str(c) for c in profile]))
        profile = data.get('passengers', None)
        if profile:
            queryset = queryset.filter(passengers__in=profile)
            filter_list.append('Passenger = %s' %
                               " OR ".join([str(c) for c in profile]))
        non_client_passengers = data.get('non_client_passengers', None)
        if non_client_passengers:
            queryset = queryset.filter(
                non_client_passengers__icontains=non_client_passengers)
            filter_list.append('Non-client passengers field contains "%s"'
                               % non_client_passengers)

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
                filter_list.append('%s = on or after %s' %
                                   (str(field), start))
            end = data.get('date_range_end', None)
            if end:
                queryset = queryset.filter(**{'%s__lte' % field: end})
                filter_list.append('%s = on or before %s' %
                                   (str(field), end))

        self.filter_list = filter_list

        return queryset

    def get_context_data(self, *args, **kwargs):
        """
        Add to the context for this view.
        """
        context = super(TrackedListView, self).get_context_data(*args,
                                                                **kwargs)
        context['form'] = self.form
        context['categories'] = self.request.awarnys_client.category_group\
                                                          .categories.all()
        context['active_filter'] = self.filter_list

        return context


class TrackedDetailView(core_views.ObjPermissionMixin, generic.DetailView):
    template_name = 'track/tracked/detail.html'
    context_object_name = 'tracked'
    permission = 'view'

    def get_queryset(self):
        return TrackedObject.objects.for_client(self.request.awarnys_client)


class TrackedEditView(BailMixin, core_views.ObjPermissionMixin,
                        generic.DetailView):
    """
    A base view for TrackedObject add and edit views.

    Views must provide a :meth:`build_forms` method, which should set the forms
    as instance attributes.
    """
    template_name = 'track/tracked/edit.html'
    context_object_name = 'tracked'
    permission = 'edit'
    create_permission = 'edit'

    def get_queryset(self):
        """
        Get the queryset in which a specified tracked item must be found.
        """
        return TrackedObject.objects.for_client(self.request.awarnys_client)

    def get_object(self, *args, **kwargs):
        """
        Returns the object the view is displaying.

        If `pk` is specified from the URLConf we edit an existing account.
        If `pk` is not specified and `category_slug` is specified we create
        a new TrackedObject of that category.
        If both `pk` and `category_slug` are specified we create a new
        TrackedObject of that category as a child of the `pk` TrackedObject.
        """
        if hasattr(self, 'object'):
            # Don't recreate the object if it has already been built and
            # saved as self.object.
            return self.object
        pk = self.kwargs.get('pk', None)
        category_slug = self.kwargs.get('category_slug', None)
        self.tracked_parent = None
        if pk is None:
            if not self.check_permission(
                specific_permission=self.create_permission):
                raise Bail(reverse('dashboard-dashboard'),
                           _("You are not allowed to create a tracked item."))

            object = TrackedObject(client=self.request.awarnys_client)

            # User is creating a new tracked object associated with the
            # the specified category.
            categories = self.request.awarnys_client.category_group\
                       .categories.filter(top_category=True)
            object.category = self.get_category(category_slug, categories)
            return object

        object = super(TrackedEditView, self).get_object(*args, **kwargs)
        if category_slug:
            # User is creating a CHILD of the specified tracked object,
            # associated with the specified category.
            self.tracked_parent = object
            object = TrackedObject(client=self.request.awarnys_client,
                                   parent=self.tracked_parent)
            categories = self.tracked_parent.category.associated_categories\
                       .all()
            object.category = self.get_category(category_slug, categories)
        return object

    def get_category(self, slug, categories):
        try:
            category = categories.get(slug=slug)
        except Category.DoesNotExist:
            raise Bail(reverse('dashboard-dashboard'),
                       "The specified tracked item category does not exist.")
        return category

    def build_forms(self):
        # is_aircraft_form = getattr(self, 'is_aircraft_form', False)
        if getattr(self, 'is_aircraft_form', False):
            self.tracked_form = forms.AircraftForm(
                request=self.request,
                instance=self.object,
                **get_form_kwargs(self.request))
        else:
            self.tracked_form = forms.TrackedObjectForm(
                request=self.request,
                instance=self.object,
                **get_form_kwargs(self.request))

        self.tracked_form.fields['title'].required = False
        if not self.object.pk:
            del self.tracked_form.fields['active']

    def get_context_data(self, *args, **kwargs):
        """
        Returns a context dictionary for use in the template(s).
        """
        return super(TrackedEditView, self).get_context_data(
            tracked_parent=self.tracked_parent,
            tracked_form=self.tracked_form,
            *args, **kwargs
        )

    def is_valid(self):
        """
        Check to see if all forms validate.

        This default method assumes that the view's :meth:`build_forms` method
        will add a :attr:`tracked_form`. If this is not the case, this method
        should be overridden.
        """
        return self.tracked_form.is_valid()

    def get(self, *args, **kwargs):
        self.object = self.get_object()
        self.build_forms()
        return self.render_to_response(self.get_context_data())

    def post(self, *args, **kwargs):
        self.object = self.get_object()
        self.build_forms()

        if not self.is_valid():
            return self.render_to_response(self.get_context_data())

        if hasattr(self, 'is_aircraft_form'):
            """ Ick, I am not nuts about doing this as it further keeps
                dependencies on aircraft, however I'm not seeing the
                forrest through the trees -ga """
            if self.tracked_form.cleaned_data.get('delete', False):
                self.object.delete()
                messages.success(self.request, _("Aircraft deleted."),
                                 fail_silently=True)
                return http.HttpResponseRedirect(
                    reverse('aircraft-list'))

        self.object = self.tracked_form.save()
        next_url = Info(self.object).detail_url()

        if 'submitanother' in self.request.POST:
            return http.HttpResponseRedirect(self.request.path)
        return http.HttpResponseRedirect(next_url)

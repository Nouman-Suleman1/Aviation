import json, socket, logging

from django import http
from django.contrib.sites.models import Site
from django.urls import reverse
from django.shortcuts import render
from django.views import generic

from jsonit.http import JSONResponse

from aviation.apps.account import decorators, forms, models, utils
from aviation.apps.account.views import ClientOnlyMixin
from aviation.apps.enterprise.models import Company
from aviation.apps.services import models as service_models
from aviation.apps.identities import models as identities_models
from aviation.apps.subscriptions import models as subscriptions_models
from aviation.apps.utils.auth import login_user
from aviation.apps.utils.utils import is_ajax


logger = logging.getLogger(__name__)


@decorators.non_client_view
def register_client(request, template_name='client/register-client.html'):
    """
    Register a new user and client at the same time.

    And the company too
    """

    user_form = forms.UserForm(data=request.POST or None)
    # TODO map company and short_name to name, slug

    if request.POST:
        post_data = {
            'name': request.POST['company'],
            'slug': request.POST['short_name'],
            'service_level': request.POST['awarnys_service_level']
        }
    else:
        post_data = None

    client_form = forms.SignupForm(user=None, data=post_data)

    if is_ajax(request):
        template_name = 'client/register-client.ajax.html'

    if request.POST and is_ajax(request) and (not user_form.is_valid()
                                               or not client_form.is_valid()):

        # this is borrowed from django-jsonit, but that is for class-based
        # views.  It's easier to keep this in a function.
        data = {
            'messages': [],
            'details': {},
            'success': False
        }

        for field, errors in list(user_form.errors.items()):
            if field != '__all__':
                field = user_form[field].auto_id
            if field:
                form_errors = data['details'].setdefault('form_errors', {})
                error_list = form_errors.setdefault(field, [])
                error_list.extend(errors)

        for field, errors in list(client_form.errors.items()):
            if field != '__all__':
                field = client_form[field].auto_id
            if field:
                form_errors = data['details'].setdefault('form_errors', {})
                error_list = form_errors.setdefault(field, [])
                error_list.extend(errors)

        return http.HttpResponse(json.dumps(data),
                                 content_type='application/json')

    redirect_to = request.GET.get('next',
                                      reverse('dashboard-dashboard'))

    if user_form.is_valid() and client_form.is_valid():

        user = user_form.save()
        identity = identities_models.Identity(user=user)
        identity.save()

        client_form = forms.SignupForm(user=user, data=post_data)
        client = client_form.save()
        # Create new ClientProfile for Client creator.
        profile = models.ClientProfile(client=client,
                                       user=user, email=user.email)
        profile.permissions_set.update(['edit', 'view'])
        profile.save()

        # create the client company
        Company.objects.create(
                client=client, name='{}'.format(client.name), active=True)

        # get the service level
        service_level = (
            service_models.ServiceLevel.objects
            .get(name=request.POST.get('awarnys_service_level'))
        )
        subscriptions_models.Subscription.objects.create(
            client=client,
            created_by=profile.user.identity,
            level=service_level
        )
        try:
            utils.send_welcome_emails(profile, client, service_level)
        except socket.timeout:
            logger.info('=========email timed out =========')

        # Log in as this new user.
        login_user(request, user)

        # clear the clients list cache
        utils.clear_clients_list_cache(request)

        url = reverse('marketing-welcome')

        # Welcome page will redirect to 'next'
        url += "?next={}".format(redirect_to)

        if is_ajax(request):
            data = {
                'messages': [],
                'details': {},
                'redirect': url,
                'success': True,
                # 'auth_token':
                # 'login_url':
            }
            return http.HttpResponse(
                json.dumps(data),
                content_type='application/json')

        return http.HttpResponseRedirect(url)

    context = {
        'user_form': user_form,
        'client_form': client_form,
        'next': redirect_to,
    }

    return render(request, template_name, context)


class CreateClient(ClientOnlyMixin, generic.edit.CreateView):
    """
    Sign up a new client for one of the awarnys services.
    """
    template_name = 'client/add_account.html'
    form_class = forms.SignupForm

    def get_form_kwargs(self, **kwargs):
        kwargs = super(CreateClient, self).get_form_kwargs(**kwargs)
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        """
        Create the initial profile for the client.
        Assign the profile to ``self.profile`` and the client to
        ``self.object`` so they can be used in views that subclass
        this view class.
        """
        self.object = form.save()
        self.profile = models.ClientProfile(
            client=self.object,
            user=self.request.user,
            first_name=self.request.user_profile.first_name,
            last_name=self.request.user_profile.last_name,
            email=self.request.user_profile.email,
            avatar=self.request.user_profile.avatar,
        )
        self.profile.permissions_set.update(['edit', 'view'])
        self.profile.save()
        # get the service level
        self.service_level = (service_models.ServiceLevel.objects
                              .select_related('vertical')
                              .get(pk=self.request.POST.get('service_level'))
                              )
        subscriptions_models.Subscription.objects.create(
            client=self.profile.client,
            created_by=self.profile.user.identity,
            level=self.service_level
        )
        welcome_url = utils.redirect_client_url(
            self.request, form.cleaned_data['slug'],
            'marketing-welcome')
        dashboard_url = reverse('dashboard-dashboard')
        welcome_url += "?next={}".format(dashboard_url)
        return http.HttpResponseRedirect(welcome_url)

    def get_context_data(self, **kwargs):
        ctx = super(CreateClient, self).get_context_data(**kwargs)
        ctx['site'] = Site.objects.get_current()
        return ctx


class SessionLogin(ClientOnlyMixin,
                   generic.View):
    """
    POST to this endpoint to set request.user, saved in session.
    """
    def post(self, request, *args, **kwargs):
        """
        Log in user, saved in session.
        """
        login_user(request, request.user)
        return JSONResponse(request, **kwargs)

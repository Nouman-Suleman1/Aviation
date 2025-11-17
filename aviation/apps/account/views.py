import json

from django import http
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import send_mail
from django.urls import reverse
from django.shortcuts import redirect, render, get_object_or_404
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views import generic

from aviation.apps.account import decorators, forms, models, utils
from aviation.apps.account.signals import profile_claimed
from aviation.apps.utils.auth import login_user
from aviation.apps.utils.utils import is_ajax


class ClientOnlyMixin(object):

    def dispatch(self, request, *args, **kwargs):
        """
        Redirect to the user's dashboard if viewing a url that does not
        match the client or that the user doesn't have a profile with.
        """
        if not request.user.is_authenticated:
            url = '{0}?next={1}'.format(settings.LOGIN_URL, request.path)
            return redirect(url)

        if request.user_profile:
            return super(ClientOnlyMixin, self).dispatch(request, *args,
                                                         **kwargs)

        if len(request.awarnys_client_list['client_list']) == 1:
            # no choice to be made, switch to the only client
            return utils.redirect_to_client(
                request, request.awarnys_client_list['client_list'][0].slug)
        else:
            return utils.redirect_to_non_client(request,
                                                url=reverse('choose-client'))


class PermissionMixin(ClientOnlyMixin):
    """
    View mixin that requires the user to have a client-wide permission.
    """
    permission = None

    def dispatch(self, request, *args, **kwargs):
        """
        Raise an Http404 exception if the user has a profile but no permission.
        """
        if not self.permission:
            raise ImproperlyConfigured("The 'permission' attribute was not "
                                       "set.")
        if request.user.is_authenticated and request.user_profile and self.permission not in request.user_profile.client_permissions:
            return self.no_permission(request)
        return super(PermissionMixin, self).dispatch(request, *args, **kwargs)

    def no_permission(self, request):
        """
        A hook method to return a response when the user does not have
        permission (or raise ``Http404``).

        Default behaviour is to raise ``Http404``.
        """
        raise http.Http404("%s does not have the %s permission." % (
            request.user_profile, self.permission))


class ObjPermissionMixin(ClientOnlyMixin):
    """
    View mixin that will automatically raise a 404 if the view uses a
    ``get_object`` method and the current user does not have permission
    to that object.

    Alternatively, the :meth:`check_permission` method can be used manually to
    check if a user has a specific permission (either globally, or in at least
    one group).
    """
    permission = None

    def get_object(self):
        obj = super(ObjPermissionMixin, self).get_object()
        if not self.check_permission(obj):
            raise http.Http404
        return obj

    def check_permission(self, obj=None, specific_permission=None):
        """
        Checks if a user has permission, either to an individual object (by
        providing the ``obj`` parameter) or has that permission general.

        For an object permission test, returns either ``True`` or ``False``.

        For generic permission tests, returns ``True`` if the user has the
        permission globally.
        """
        permission = specific_permission or self.permission
        if not permission:
            raise ImproperlyConfigured("The 'permission' attribute was not set.")
        if obj:
            return self.request.user.has_perm(permission, obj)

        client_perm = self.get_permissions(permission)
        return client_perm

    def get_permissions(self, permission):
        """
        A hook method which retrieves the generic permissions for a client
        profile.
        """
        return utils.get_profile_permissions(
            self.request.user_profile,
            permission
        )


class AccountDisabledView(generic.TemplateView):
    template_name = 'static/account_disabled.html'


@decorators.non_client_view
def register(request, template_name='registration/signup.html'):
    """
    Register a new user.

    A user can get to this page by either directly visiting the
    page, or by an email invitation link from a client admin.

    If that is the case, the next querystring will contain
    /claim/<hash>/  In order to provide for an easier experience,
    we'll parse that query string if it exists and pre-fill
    some of the form fields.
    """

    form = forms.UserForm(data=request.POST or None)
    redirect_to = request.GET.get('next', '')
    client_name = ""

    claim_hash = request.GET.get('claim')
    if claim_hash:
        try:
            profile_claim = (
                models.ProfileClaim.objects.select_related('profile__client')
                    .get(hash=claim_hash))
        except models.ProfileClaim.DoesNotExist:
            return redirect('dashboard')

        try:
            client_profiles = models.ClientProfile.objects.filter(
                user__email=profile_claim.profile.email
            )
        except models.ClientProfile.DoesNotExist:
            pass
        else:
            if client_profiles:
                form = forms.UserForm(data=request.POST or None, clients=True)

        form.initial = {
            'email': profile_claim.profile.email,
            'first_name': profile_claim.profile.first_name,
            'last_name': profile_claim.profile.last_name
        }

        redirect_to = profile_claim.get_absolute_url()
        client_name = profile_claim.profile.client.name.title()

    context = {
        'form': form,
        'next': redirect_to,
        'client_name': client_name,
    }

    if is_ajax(request):
        template_name = 'registration/signup.ajax.html'

    if request.POST and is_ajax(request) and not form.is_valid():

        # this is borrowed from django-jsonit, but that is for class-based
        # views.  It's easier to keep this in a function.
        data = {
            'messages': [],
            'details': {},
            'success': False
        }

        for field, errors in list(form.errors.items()):
            if field != '__all__':
                field = form[field].auto_id
            if field:
                form_errors = data['details'].setdefault('form_errors', {})
                error_list = form_errors.setdefault(field, [])
                error_list.extend(errors)

        return http.HttpResponse(json.dumps(data),
                                 content_type='application/json')

    if form.is_valid():
        user = form.save()

        # Log in as this new user.
        login_user(request, user)

        url = redirect_to if redirect_to else reverse('dashboard-dashboard')

        # clear the clients list cache
        utils.clear_clients_list_cache(request)

        if is_ajax(request):
            data = {
                'messages': [],
                'details': {},
                'redirect': url,
                'success': True
            }
            return http.HttpResponse(
                json.dumps(data),
                content_type='application/json')

        return http.HttpResponseRedirect(url)

    return render(request, template_name, context)


def claim_profile(request, hash):
    """
    Claim an "anonymous" profile (i.e. one that is not currently tied to a
    user).
    """
    try:
        claim = (
            models.ProfileClaim.objects.select_related('profile__client')
                .get(hash=hash)
        )
    except models.ProfileClaim.DoesNotExist:
        claim = None

    if claim and not claim.profile.active:
        # Profile was made inactive by an admin.
        return redirect('account-disabled')

    if not claim:
        # Users who already have a profile don't need to be here. However in
        # the future, potentially there could be some method for merging
        # profiles?
        messages.error(
            request, _(
                "That was not a valid invitation code. Maybe it has already "
                "been used?"
            ),
            fail_silently=True)
        return http.HttpResponseRedirect(reverse('dashboard-dashboard'))

    if not request.user.is_authenticated:
        return redirect('{url}?claim={hash}'.format(
            url=reverse('register'), hash=hash))

    profile = claim.profile
    client = profile.client

    if client in utils.get_profiles(request.user):
        # Users who already have a profile don't need to be here. However in
        # the future, potentially there could be some method for merging
        # profiles?
        messages.info(request, _("You can't claim a new profile for the "
                                 "\"%(client)s\" account because you already "
                                 "have an existing profile.")
                      % {'client': client},
                      fail_silently=True)
        return http.HttpResponseRedirect(client.get_absolute_url())

    profile.user = request.user
    profile.save()
    claim.delete()
    profile_claimed.send(client, profile=profile)
    return http.HttpResponseRedirect(client.get_absolute_url())


class GetAuthTokens(generic.View):
    """
    Return a JSON list of authentication token for each of a user's profiles
    when valid authentication details are provided.
    """

    def post(self, request, *args, **kwargs):
        user = authenticate(
            username=request.POST.get('username'),
            password=request.POST.get('password'),
        )
        if not user:
            return http.HttpResponseForbidden()

        tokens = []
        for profile in user.clientprofile_set.order_by('client__name'):
            token = models.AuthToken.objects.get_or_create(profile=profile)[0]
            tokens.append({'name': profile.client.name, 'token': token.token})
        content = json.dumps(tokens)
        return http.HttpResponse(content, content_type='application/json')


class Manage(ClientOnlyMixin, generic.TemplateView):
    template_name = 'manage/base.html'


def _send_claim_email(email, profile, request, **extra_context):
    """
    Send a "claim profile" email.
    """
    try:
        claim = models.ProfileClaim.objects.get(profile=profile)
    except models.ProfileClaim.DoesNotExist:
        claim = models.ProfileClaim()
        claim.profile = profile
        claim.invited_by = request.user_profile

    claim.sent = timezone.now()
    claim.save()

    url = request.build_absolute_uri(claim.get_absolute_url())

    subject = render_to_string('client/emails/invitation_subject.txt') \
        .strip()

    message_context = {
        'url': url,
        'user': request.user_profile,
    }

    message_context.update(extra_context)

    message = render_to_string(
        'client/emails/invitation_message.txt', message_context)

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email]
    )


@decorators.client_view
@decorators.client_permission_required('edit')
def resend_invitation(request, pk=None):
    """ Resends an invitation to awarnys """
    if not pk:
        raise http.Http404

    user = get_object_or_404(models.ProfileClaim,
                             profile__pk=pk,
                             profile__client=request.awarnys_client)

    _send_claim_email(user.profile.email, user.profile,
                      request)

    if is_ajax(request):
        context = {
            'name': str(user.profile),
            'profile_claim': models.ProfileClaim.objects
                .get(profile=user.profile),
            'resent': True
        }
        return render(request, "people/includes/profile_claim.html", context)

    return http.HttpResponseRedirect(reverse('client-profile-edit',
                                             kwargs={'pk': pk}))


@login_required
def switch_client(request, slug):
    """
    Switch to a different client.
    """
    try:
        models.ClientProfile.objects.get(
            user=request.user, client__slug=slug, active=True)
    except models.ClientProfile.DoesNotExist:
        return redirect(reverse('choose-client'))

    return utils.redirect_to_client(request, slug)


def PayeeList(request, template_name=''):
    pass

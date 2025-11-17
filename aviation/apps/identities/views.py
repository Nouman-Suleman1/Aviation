import re
import logging

from django.utils import timezone
from django.conf import settings
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import PasswordResetView
from django.contrib.sites.models import Site
from django.core.mail import send_mail
from django.urls import reverse
from django.views import generic
from django.views.decorators.cache import never_cache
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.shortcuts import redirect
from django.utils.http import urlsafe_base64_decode
from django.template.loader import render_to_string
from django.template.response import TemplateResponse
from django.views.decorators.csrf import  csrf_exempt

from aviation.apps.account import utils as account_utils
from aviation.apps.authorization import utils as auth_utils
from aviation.apps.identities import forms
from aviation.apps.core.utils import date_format

logger = logging.getLogger(__name__)


@csrf_exempt
@never_cache
def login(request, template_name='registration/login.html', redirect_field_name=REDIRECT_FIELD_NAME):
    """Displays the login form and handles the login action."""
    redirect_to = request.GET.get(redirect_field_name, '')
    form = forms.LoginForm(request=request, data=request.POST or None)

    if request.user.is_authenticated:
        return redirect('dashboard-dashboard')

    request.session.set_test_cookie()
    if form.is_valid():
        # Light security check -- make sure redirect_to isn't garbage.
        if not redirect_to or ' ' in redirect_to:
            redirect_to = settings.LOGIN_REDIRECT_URL

        # Heavier security check -- redirects to http://example.com should
        # not be allowed, but things like /view/?param=http://example.com
        # should be allowed. This regex checks if there is a '//' *before*
        # a question mark.
        elif '//' in redirect_to and re.match(r'[^\?]*//', redirect_to):
            # Additionally, redirecting to a subdomain of the current site
            # is also permitted.
            to_host = re.search('//([^/]*)/?', redirect_to).group(1)
            if not to_host.endswith(Site.objects.get_current().domain):
                redirect_to = settings.LOGIN_REDIRECT_URL
        from django.contrib.auth import login
        login(request, form.cleaned_data['user'])
        account_utils.clear_clients_list_cache(request)

        if request.session.test_cookie_worked():
            request.session.delete_test_cookie()

        response = HttpResponseRedirect(redirect_to)

        # Obtain JWT token for this user and set in cookie
        user, token = auth_utils.get_auth_token(
            form.cleaned_data['email'],
            form.cleaned_data['password']
        )
        response.set_cookie('JWT', token, httponly=True)

        # expire the session to expire on browser close, or default (2-weeks) depending on if the user clicked
        # "remember me"
        if not form.cleaned_data['remember_me']:
            request.session.set_expiry(0)
            request.session['remember_me'] = False
        else:
            request.session['remember_me'] = True

        return response

    return render(request, template_name, {
        'form': form,
        redirect_field_name: redirect_to,
    })


@csrf_exempt
@never_cache
def logout(request):
    response = HttpResponseRedirect("/identity/login")
    response.delete_cookie('JWT')
    response.delete_cookie('sessionid')
    response.delete_cookie('last_touch')
    return response


@never_cache
def password_reset_confirm(
        request, uidb64=None, token=None,
        template_name='registration/password_reset_confirm.html',
        token_generator=default_token_generator,
        set_password_form=SetPasswordForm, post_reset_redirect=None,
        current_app=None, extra_context=None):
    """
    View that checks the hash in a password reset link and presents a
    form for entering a new password.

    Unfortunately, this is a straight copy and paste from
    django.contrib.auth.views.password_reset_confirm.

    In order to provide functionality to Awarnys that is mandated by
    the spec, an email needs to be sent upon submission of the password
    reset form. Duplicating code here is the only way I see it being
    possible. If someone can prove me wrong, I'd appreciate it.
    """
    assert uidb64 is not None and token is not None  # checked by URLconf
    if post_reset_redirect is None:
        post_reset_redirect = reverse('password-reset-complete')
    try:
        uid_int = urlsafe_base64_decode(uidb64)
        user = User.objects.get(id=uid_int)
    except (ValueError, User.DoesNotExist):
        user = None

    if user is not None and token_generator.check_token(user, token):
        validlink = True
        if request.method == 'POST':
            form = set_password_form(user, request.POST)
            if form.is_valid():
                form.save()

                subject = render_to_string(
                    'registration/password_changed_subject.txt').strip()

                # Send an email to the user letting them know the password has
                # been changed.
                message = render_to_string(
                    'registration/password_changed_email.txt', {
                        'date': date_format(timezone.now())
                    })

                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email]
                )
                ## End our alterations to this function

                return HttpResponseRedirect(post_reset_redirect)
        else:
            form = set_password_form(None)
    else:
        validlink = False
        form = None
    context = {
        'form': form,
        'validlink': validlink,
    }
    if extra_context is not None:
        context.update(extra_context)

    return TemplateResponse(request, template_name, context)


class Client(generic.TemplateView):
    """
    This view handles the client choice form.
    If a user is associated with more than one client
    present a list of clients to choose from.
    """

    clients = None
    template_name = 'client/choose-client.html'

    def dispatch(self, request, *args, **kwargs):
        """
        Check that the user is indeed logged in and if not redirect
        """
        if not request.user.is_authenticated:
            url = '{0}?next={1}'.format(settings.LOGIN_URL, request.path)
            return redirect(url)

        return super(Client, self).dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        """
        Redirect user to sole client if just one,
        otherwise show template.
        """
        if len(request.awarnys_client_list['client_list']) == 1:
            # no choice to be made, switch to the only client
            return account_utils.redirect_to_client(
                request, request.awarnys_client_list['client_list'][0].slug)

        # return render(request, self.template_name, context=context)
        return super(Client, self).get(request, *args, **kwargs)


class AwarnysPasswordResetView(PasswordResetView):
        form_class = forms.PasswordResetForm

        def dispatch(self, *args, **kwargs):
            self.get_current_domain()
            return super().dispatch(*args, **kwargs)

        def get_current_domain(self):
            current_domain = self.request.META['HTTP_HOST']
            self.extra_email_context = {
                'current_domain': current_domain
            }


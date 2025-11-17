import logging
from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth import forms as auth_forms
from django.utils.translation import gettext as _
from django.contrib.auth.models import User
from aviation.apps.identities.models import Identity
from aviation.apps.account.models import ClientProfile

logger = logging.getLogger(__name__)


class LoginForm(forms.Form):
    email = forms.EmailField(label=_("Email address"))
    password = forms.CharField(widget=forms.PasswordInput(render_value=False))
    remember_me = forms.BooleanField(required=False, widget=forms.CheckboxInput())

    def __init__(self, request=None, *args, **kwargs):
        """
        If request is passed in, the form will validate that cookies are
        enabled. Note that the request (a HttpRequest object) must have set a
        cookie with the key TEST_COOKIE_NAME and value TEST_COOKIE_VALUE before
        running this validation.
        """
        self.request = request
        super(LoginForm, self).__init__(*args, **kwargs)

    def clean(self):
        email = self.cleaned_data.get('email')
        password = self.cleaned_data.get('password')

        if email and password:
            user = authenticate(username=email, password=password)
            if user is None:
                raise forms.ValidationError(_("Incorrect email address or password."))
            elif not user.is_active:
                raise forms.ValidationError(_("This account is inactive."))
            self.cleaned_data['user'] = user

        if self.request:
            if not self.request.session.test_cookie_worked():
                logger.info('======================Exception===================')
                logger.info(Exception)
                raise forms.ValidationError(_("Your Web browser doesn't appear to have cookies enabled. Cookies are required "
                                              "for logging in."))

        return self.cleaned_data


class UserChangeForm(forms.ModelForm):
    first_name = forms.CharField(label=_('First Name'), max_length=30, widget=forms.TextInput(attrs={'placeholder': _('First Name')}))
    last_name = forms.CharField(label=_('Last Name'), max_length=30, widget=forms.TextInput(attrs={'placeholder': _('Last Name')}))
    email = forms.CharField(label=_('Email Address'), widget=forms.TextInput(attrs={'placeholder': _('Email Address')}))

    def __init__(self, *args, **kwargs):
        super(UserChangeForm, self).__init__(*args, **kwargs)
        # Make all fields required.
        for field in list(self.fields.values()):
            field.required = True

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name')


class AvatarWidget(forms.ClearableFileInput):
    template_with_initial = '%(input)s' \
                            '<a href="#" class="btn btn-basic">Browse...</a> %(clear_template)s'

    template_with_clear = '<label for="%(clear_checkbox_id)s">' \
                          '%(clear)s %(clear_checkbox_label)s</label>'


class IdentityChangeForm(forms.ModelForm):
    class Meta:
        model = Identity
        exclude = ('user', 'language',)
        widgets = {'avatar': AvatarWidget}


class ClientProfileChangeForm(forms.ModelForm):
    class Meta:
        model = ClientProfile
        exclude = ('active', 'description', 'user', 'client', '_permissions',)


class PasswordResetForm(auth_forms.PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super(PasswordResetForm, self).__init__(*args, **kwargs)
        self.fields['email'].label = _("Email address")


class AuthTokenForm(forms.Form):
    """
    Form to regenerate an auth token.
    """
    regenerate_token = forms.BooleanField(required=False)

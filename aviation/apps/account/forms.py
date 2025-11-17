from django import forms
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth import forms as auth_forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from aviation.apps.account import models
from aviation.apps.account import middleware, utils
from aviation.apps.services import models as service_models
from aviation.apps.track import models as track_models


class SignupForm(forms.ModelForm):
    """
    Form for signing up a new client.
    """
    name = forms.CharField(label=_("Company or Group Name"),
                           max_length=30,
                           help_text=_('Examples: Apple, Wells Fargo'),
                           widget=forms.TextInput(attrs={'placeholder': 'Company or Group name'}))
    slug = forms.RegexField(label=_('Short name (this will be part of the address for your account)'),
                            max_length=30,
                            regex=r'^[-_\w]+$',
                            help_text=_('Alphanumeric characters only (letters, digits, hyphens, and underscores).'),
                            widget=forms.TextInput(attrs={'placeholder': 'Short name'}),
                            error_messages={'required': 'This text must contain only letters, numbers, hyphens, and underscores.'})
    sandbox = forms.ModelChoiceField(required=False,
                                     queryset=models.Client.objects
                                     .filter(sandbox_template=True),
                                     widget=forms.RadioSelect)
    service_level = forms.ModelChoiceField(
        label=_('Pick your Plan'),
        required=True,
        queryset=service_models.ServiceLevel.objects.none(),
        widget=forms.Select()
    )

    class Meta:
        model = models.Client
        fields = ('name', 'slug')

    def __init__(self, user, *args, **kwargs):
        super(SignupForm, self).__init__(*args, **kwargs)
        self.user = user
        sandboxes = self.fields['sandbox'].queryset
        if not sandboxes:
            del self.fields['sandbox']
        else:
            self.fields['sandbox'].empty_label = _(
                'Blank template (choose Vertical)')
            self.fields['sandbox'].label = _(
                'New client template')

        vertical = track_models.CategoryGroup.objects.get(
            name=settings.SERVICE_LEVEL_VERTICAL)
        self.fields['service_level'].queryset = \
            service_models.ServiceLevel.objects.active(
                category_group=vertical)

    def clean_slug(self):
        subdomain = middleware.SubdomainMiddleware.installed
        slug = self.cleaned_data['slug'].lower()
        if not subdomain:
            if not utils.client_url('/%s/' % slug):
                raise forms.ValidationError(_('Sorry, that site address is '
                                              'reserved.'))
        try:
            models.Client.objects.get(slug__iexact=slug)
        except models.Client.DoesNotExist:
            return slug

        if subdomain:
            message = _('The site address "%(site)s/%(slug)s/" is '
                        'already taken. Please try another name.')
        else:
            message = _('The short name "%(slug)s" is '
                        'already taken. Please try another name.')
        raise forms.ValidationError(message % {'slug': slug})

    def save(self, commit=True):
        client = super(SignupForm, self).save(commit=False)
        client.owner = self.user

        # Set the category group.
        client.category_group = track_models.CategoryGroup.objects \
            .get(name='Primary')
        if commit:
            client.save()
        return client


class UserForm(auth_forms.UserCreationForm):
    """
    Form used to create a new user.
    """
    # Override field definitions.
    email = forms.EmailField(
        label=_('Email address'),
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': _('Email address')})
    )
    first_name = forms.CharField(
        label=_('First name'),
        required=True,
        max_length=30,
        widget=forms.TextInput(attrs={
            'placeholder': _('First name')})
    )
    last_name = forms.CharField(
        label=_('Last name'),
        required=True,
        max_length=30,
        widget=forms.TextInput(attrs={
            'placeholder': _('Last name')})
    )
    password1 = forms.CharField(
        label=_("Password"),
        widget=forms.PasswordInput(attrs={
            'placeholder': _('Choose a password')}),
        max_length=settings.AWARNYS_MAXIMUM_PASSWORD_LENGTH,
    )
    password2 = forms.CharField(
        label=_("Password confirmation"),
        widget=forms.PasswordInput(attrs={
            'placeholder': _('Confirm your password')}),
        help_text=_("Enter the same password as above, for verification.")
    )

    def __init__(self, *args, **kwargs):
        clients = kwargs.pop('clients', None)
        super(UserForm, self).__init__(*args, **kwargs)
        # del self.fields['username']
        if clients:
            del self.fields['password2']
            self.fields['password1'].widget = forms.PasswordInput(
                attrs={'placeholder': _('Password')}
            )

    class Meta:
        fields = ('first_name', 'last_name', 'email')
        model = get_user_model()

    def clean_password1(self):
        email = self.cleaned_data['email']
        password1 = self.cleaned_data['password1']
        UserModel = get_user_model()
        try:
            user = UserModel._default_manager.get(email__iexact=email)
        except UserModel.DoesNotExist:
            self.user = None
        else:
            # found user, verify password
            self.user = authenticate(email=user.email,
                                     password=password1)
            if not self.user:
                raise ValidationError(
                    _('The email address you entered is already in use. '
                      'Please use the login password for that email address'
                      'when creating a new account.')
                )
        return password1

    def save(self, commit=True):
        """
        Save the user.
        """
        user = super(UserForm, self).save(commit=False)
        if commit:
            email = self.cleaned_data['email']
            UserModel = self._meta.model
            try:
                user = UserModel._default_manager.get(email__iexact=email)
            except UserModel.DoesNotExist:
                # Create a unique username from email address.
                # This username is required, but unused by us.
                user.username = utils.username_from_email(email)
                user.save()
        return user

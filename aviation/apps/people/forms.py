#!/usr/bin/env python
# pylint: disable=E1102

from django import forms
from django.conf import settings
from django.contrib.auth import forms as auth_forms
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from aviation.apps.account import models as account_models
from aviation.apps.enterprise import models as enterprise_models


class UserEmailForm(forms.ModelForm):
    email = forms.CharField(label=_('Email Address'),
                                widget=forms.TextInput(attrs={
                                    'placeholder': _('Email Address')}))

    class Meta:
        model = User
        fields = ('email',)


class PasswordChangeForm(auth_forms.PasswordChangeForm):
    """
    Override the Django form in order to add placeholder text.
    """
    old_password = forms.CharField(
        label=_("Old password"),
        widget=forms.PasswordInput(attrs={
            'placeholder': _('Current Password')}),
        max_length=settings.AWARNYS_MAXIMUM_PASSWORD_LENGTH,
    )
    new_password1 = forms.CharField(
        label=_("New password"),
        widget=forms.PasswordInput(attrs={
            'placeholder': _('New Password')}),
        max_length=settings.AWARNYS_MAXIMUM_PASSWORD_LENGTH,
    )
    new_password2 = forms.CharField(
        label=_("New password confirmation"),
        widget=forms.PasswordInput(attrs={
            'placeholder': _('Confirm New Password')}),
        max_length=settings.AWARNYS_MAXIMUM_PASSWORD_LENGTH,
    )


class BaseProfileForm(forms.ModelForm):
    """
    Base form class for add/editing a profile.
    """

    email = forms.EmailField(label=_('Email'), required=True,
                             widget=forms.TextInput(attrs={
                                 'placeholder': _('Email Address')}))
    first_name = forms.CharField(label=_('First Name'), max_length=30,
                                 widget=forms.TextInput(attrs={
                                     'placeholder': _('First Name')}))
    last_name = forms.CharField(label=_('Last Name'), max_length=30,
                                widget=forms.TextInput(attrs={
                                    'placeholder': _('Last Name')}))

    class Meta:
        model = account_models.ClientProfile
        fields = '__all__'

    def clean_email(self):
        value = self.cleaned_data['email']
        email = value.lower()
        qs = self.instance.client.profiles.all()
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        profiles = list(qs.filter(Q(email__iexact=email) |
            Q(user__email__iexact=email)))
        if profiles:
            raise forms.ValidationError(_("%(person)s is already associated "
                "with this email address.") % {'person': profiles[0]})
        return value

    def save(self, *args, **kwargs):
        if self.fields.get('admin'):
            if self.cleaned_data['admin']:
                perms = ('view', 'edit', )
            else:
                perms = ()
            self.instance.permissions_set = set(perms)

        return super(BaseProfileForm, self).save(*args, **kwargs)


class ProfileAddForm(BaseProfileForm):

    admin = forms.BooleanField(label=_('Administrator'), required=False)

    class Meta(BaseProfileForm.Meta):
        fields = ('email', 'first_name', 'last_name', 'active')

    def __init__(self, client, *args, **kwargs):
        super(ProfileAddForm, self).__init__(*args, **kwargs)
        self.instance.client = client


class ProfileEditForm(BaseProfileForm):
    """
    Administrators form to edit a ClientProfile.
    """
    admin = forms.BooleanField(label=_('Administrator'), required=False)
    delete = forms.BooleanField(label=_('Delete'), required=False)

    class Meta(BaseProfileForm.Meta):
        fields = (
            'email',
            'first_name',
            'last_name',
            'active',
            'receive_system_comments',
            'executive_reviewer'
        )

    def __init__(self, *args, **kwargs):
        super(ProfileEditForm, self).__init__(*args, **kwargs)
        self.fields['email'].required = False
        if self.instance:
            self.fields['active'].initial = self.instance.active

            if 'edit' in self.instance.permissions_set:
                self.fields['admin'].initial = True
            else:
                self.fields['admin'].initial = False

    def clean(self):
        cleaned_data = super(ProfileEditForm, self).clean()
        if cleaned_data.get('delete'):
            self._errors = {}
        return cleaned_data


class SelfProfileEditForm(BaseProfileForm):
    """
    Form for any user to edit their own ClientProfile.
    """
    class Meta(BaseProfileForm.Meta):
        fields = (
            'email',
            'first_name',
            'last_name',
            'receive_system_comments',
            'executive_reviewer'
        )


class BillingInfoForm(forms.ModelForm):
    """
    This form is used when updating ClientProfiles
    """
    class Meta:
        model = enterprise_models.BillingInfo
        fields = (
            'name', 'billing_email', 'billing_address',
            'remittance_email', 'remittance_address',
            'remittance_instructions', 'payment_terms')

    def __init__(self, client=None, is_company=False, *args, **kwargs):
        super(BillingInfoForm, self).__init__(*args, **kwargs)

        self.instance.client = client
        self.instance.is_company = is_company

        self.fields['payment_terms'].required = False

        field = self.fields['name']
        field.widget = forms.TextInput(attrs={'placeholder': _('Name')})
        field.required = False

        for field_name in ('billing_email', 'remittance_email'):
            field = self.fields.get(field_name)
            field.widget = forms.TextInput(attrs={
                'placeholder': _('Email Address')})
        for field_name in ('billing_address', 'remittance_address'):
            field = self.fields.get(field_name)
            field.widget = forms.Textarea(attrs={
                'placeholder': _('Postal Address')})
        field = self.fields.get('remittance_instructions')
        field.widget = forms.Textarea(attrs={
            'placeholder': _('Payment Instructions')})

    def clean_payment_terms(self):
        value = self.cleaned_data['payment_terms']

        if value == '':
            value = enterprise_models.BillingInfo.RECEIPT

        return value

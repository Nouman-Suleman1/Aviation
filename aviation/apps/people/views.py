import random
from jsonit.http import JSONResponse
from jsonit.views import AJAXFormMixin

from django import http
from django.conf import settings
from django.contrib import messages
from django.contrib.contenttypes.models import ContentType
from django.core.signing import Signer
from django.core.exceptions import ObjectDoesNotExist
from django.urls import reverse, reverse_lazy
from django.forms.models import modelform_factory
from django.shortcuts import redirect
from django.utils.translation import gettext_lazy as _
from django.views import generic

from aviation.apps.people import forms
from aviation.apps.invoices.forms import ExternalBillingInfoForm
from aviation.apps.account import models as account_models
from aviation.apps.account import views as core_views
from aviation.apps.enterprise import models as enterprise_models


def generate_salt():
    letters='abcdefghijklmnopqrstuvwxyz0123456789'
    return ''.join((random.choice(letters) for i in range(8)))


class ProfileList(core_views.ClientOnlyMixin, generic.ListView):
    """
    Displays a list of user profiles belonging to a client.
    """
    template_name = 'people/profile_list.html'

    def get_queryset(self):
        return (self.request.awarnys_client.profiles
                .extra(select={
                    'lower_last':
                        'lower("client_clientprofile"."last_name")',
                    'lower_first':
                        'lower("client_clientprofile"."first_name")',
                })
                .order_by('lower_last', 'lower_first'))

    def _get_perms(self, object_list):
        admins = []
        users = []

        profile_ids = [o.id for o in object_list]
        claims_qs = account_models.ProfileClaim.objects.defer("profile__id")\
            .filter(profile__client=self.request.awarnys_client)\
            .filter(profile__pk__in=profile_ids).select_related()
        claims = [p.profile_id for p in claims_qs]

        for o in list(object_list):
            '''
            **Note** the order here is important.
                An admin has edit permissions
                A regular user has "submit" permissions.
            '''
            if 'edit' in o.permissions_set:
                admins.append(o)
            else:
                users.append(o)
        return admins, users, claims

    def get_context_data(self, *args, **kwargs):
        ctx = super(ProfileList, self).get_context_data(*args, **kwargs)
        ctx['admins'], ctx['users'], \
            ctx['profile_claims'] = self._get_perms(ctx['object_list'])
        ctx['can_admin'] = 'edit' in \
            self.request.user_profile.permissions
        size = "48x48"
        url = ".48x48_q85_crop.jpg&size={}&env={}".format(size, settings.THUMBNAIL_SERVER_ENV)
        salt = generate_salt()
        signer = Signer(salt=salt)
        signature_components = signer.sign(url).split(':')
        url = url + "&key=" + salt + ":" + signature_components[1]
        ctx['full_thumb_url'] = url
        ctx['THUMBNAIL_SERVER_URL'] = settings.THUMBNAIL_SERVER_URL
        return ctx


class ProfileAdd(AJAXFormMixin,
                 core_views.PermissionMixin,
                 generic.CreateView):
    """
    Add a new ClientProfile.
    This class is specific to Awarnys aviation vertical.

    In addition to the ``account/profile_add.html`` template that is required,
    the following email templates are required, and at this point in time can
    not be overridden. If the time comes that we decide to start sending html
    emails, we should do that here.

    client/emails/invitation_subject.txt
    ------------------------------------

        This template contains no context variables.

    client/emails/invitation_message.txt
    ------------------------------------

        The following context variables are used in this template:

        ``url`` - Full URL where new user should verify their account.

        ``user`` - The ``ClientProfile`` which invited the new user to the
                   system.

        Override :meth:``get_email_context`` to add context variables.

    """
    permission = 'edit'
    form_class = forms.ProfileAddForm
    template_name = 'people/profile_add.html'
    success_url = reverse_lazy('profile-list')
    ajax_redirect = True

    def get_success_url(self):
        return reverse('profile-list')

    def send_email(self, form):
        """
        Wraps the ``_send_claim_email`` function to be able to inject
        additional context in the emails message.
        """
        core_views._send_claim_email(
            form.cleaned_data['email'],
            self.object,
            self.request,
            **self.get_email_context()
        )

    def get_email_context(self):
        """
        Override in order to add additional template context to the
        email message.
        """
        return {}

    def form_valid(self, form):
        response = super(ProfileAdd, self).form_valid(form)
        # Create blank BillingInfo record for the new profile.
        enterprise_models.BillingInfo.objects.create(
            billing_object=self.object,
            name=self.object.get_name(),
            client=self.object.client,
        )
        self.send_email(form)
        return response

    def get_form_kwargs(self):
        kwargs = super(ProfileAdd, self).get_form_kwargs()
        kwargs['client'] = self.request.awarnys_client
        return kwargs

    def get_json_details(self, details):
        """
        Add the primary key of the object to the JSON details.
        """
        if self.object:
            obj = self.object

            json_details = {
                'pk': obj.pk,
                'name': obj.public['name'],
                'email': obj.public['email'],
                'avatar': obj.public['avatar'].name,
                'active': obj.active,
                'is_admin': obj.is_admin(),
                'edit_url': obj.edit_url(),
                'unconfirmed': True
            }
        else:
            json_details = {}
        json_details.update(
            super(ProfileAdd, self).get_json_details(details))
        return json_details


class ProfileEditBase(core_views.ObjPermissionMixin,
                      AJAXFormMixin,
                      generic.UpdateView):

    def get_billinginfo_form_kwargs(self, **kwargs):
        kwargs['client'] = self.request.awarnys_client

        object_type = ContentType.objects.get_for_model(self.object)
        try:
            instance = enterprise_models.BillingInfo.objects.get(
                content_type__pk=object_type.pk,
                object_id=self.object.pk
            )
        except enterprise_models.BillingInfo.DoesNotExist:
            instance = enterprise_models.BillingInfo.objects.create(
                billing_object=self.object,
                name=self.object.get_name(),
                client=self.request.awarnys_client
            )

        kwargs['instance'] = instance
        return kwargs


class ProfileEdit(ProfileEditBase):
    """
    Edit an existing ClientProfile.
    """
    template_name = 'people/profile_edit.html'
    form_class = forms.ProfileEditForm
    model = account_models.ClientProfile
    permission = 'edit'
    ajax_redirect = False
    deleted_pk = None
    success_url = reverse_lazy('profile-list')
    # billinginfo_form = None


    def get_form(self, *args, **kwargs):
        form = super(ProfileEdit, self).get_form(*args, **kwargs)

        # Remove 'delete' field if profile cannot be deleted.
        if not self.request.user.has_perm('delete', self.object):
            del form.fields['delete']

        form_kwargs = self.get_form_kwargs()
        form_kwargs['prefix'] = 'billinginfo'
        self.billinginfo_form = forms.BillingInfoForm(
            **self.get_billinginfo_form_kwargs(**form_kwargs)
        )
        return form

    def get_context_data(self, *args, **kwargs):
        self.get_form(*args, **kwargs)
        ctx = super(ProfileEdit, self).get_context_data(
            billinginfo_form=self.billinginfo_form,
            *args, **kwargs)
        ctx['name'] = str(self.object)
        if self.is_profile_claim():
            ctx['is_awaiting_profile_claim'] = True
            ctx['profile_claim'] = (account_models.ProfileClaim.objects
                .get(profile=self.object))
        pathToJpg = self.get_object().public.get('avatar').name
        size ="48x48"
        url = "?source={}.48x48_q85_crop.jpg&size={}&env={}".format(pathToJpg,size, settings.THUMBNAIL_SERVER_ENV)
        salt = generate_salt()
        signer = Signer(salt=salt)
        signature_components = signer.sign(url).split(':')
        url = url + "&key=" + salt + ":" + signature_components[1]
        full_thumb_url = settings.THUMBNAIL_SERVER_URL + url
        ctx['full_thumb_url'] = full_thumb_url
        ctx['THUMBNAIL_SERVER_URL'] = settings.THUMBNAIL_SERVER_URL
        return ctx

    def form_valid(self, form):
        if form.cleaned_data.get('delete'):
            if self.request.user.has_perm('delete', self.object):
                # Record the deleted pk for the json response.
                self.deleted_pk = self.object.pk
                self.object.delete()
            else:
                messages.error(
                    self.request,
                    _("You don't have permission to delete this profile."),
                    fail_silently=True)
            return redirect('profile-list')

        if not self.billinginfo_form.is_valid():
            return self.form_invalid(form)
        else:
            self.billinginfo_form.save()

        return super(ProfileEdit, self).form_valid(form)

    def get_json_details(self, details):
        """
        Add details about the profile which was just edited to the JSON
        details.
        """
        if self.deleted_pk:
            json_details = {
                'pk': self.deleted_pk,
            }
        else:
            json_details = self.object.serialize()
            json_details['is_admin'] = self.object.is_admin()

            try:
                json_details['unconfirmed'] = bool(self.object.profileclaim)
            except ObjectDoesNotExist:
                pass

        json_details.update({'deleted': bool(self.deleted_pk)})
        json_details.update(super(ProfileEdit, self).get_json_details(details))
        return json_details

    def is_profile_claim(self):
        return account_models.ProfileClaim.objects.filter(
            profile__pk=self.object.id,
            profile__client=self.request.awarnys_client,
        ).exists()


class SelfProfileEdit(ProfileEditBase):
    """
    Edit your own ClientProfile.
    """
    template_name = 'people/self_profile_edit.html'
    form_class = forms.SelfProfileEditForm
    model = account_models.ClientProfile
    permission = 'edit'
    ajax_redirect = False
    success_url = reverse_lazy('profile-list')

    def get_object(self, *args, **kwargs):
        # Editing own profile.
        self.kwargs.update(pk=self.request.user_profile.pk)
        return super(SelfProfileEdit, self).get_object(*args, **kwargs)

    def get_form(self, *args, **kwargs):
        """
        Possibly remove "delete" form field.
        """
        form = super(SelfProfileEdit, self).get_form(*args, **kwargs)
        form_kwargs = self.get_form_kwargs()

        # user_email_form acts on User model so reset `instance`.
        form_kwargs['instance'] = self.request.user
        form_kwargs['prefix'] = 'user'
        self.user_email_form = forms.UserEmailForm(
            **form_kwargs
        )

        form_kwargs['prefix'] = 'billinginfo'
        self.billinginfo_form = forms.BillingInfoForm(
            **self.get_billinginfo_form_kwargs(**form_kwargs)
        )

        if self.request.POST.get('change-password'):
            del form_kwargs['instance']
        else:
            form_kwargs = {}

        form_kwargs['prefix'] = 'password'
        self.password_form = forms.PasswordChangeForm(
            user=self.request.user,
            **form_kwargs
        )

        # Track all view forms in a list. This is used by
        # django-jsonit via the get_forms() method
        self.forms_list = [form, self.billinginfo_form,
                           self.user_email_form, self.password_form]

        return form

    def get_forms(self):
        """
        Used by jsonit to collect form error information for the
        AJAX response
        """
        form_list = getattr(self, 'forms_list', [])
        if not self.request.POST.get('change-password'):
            try:
                form_list.remove(self.user_email_form)
            except ValueError:
                pass
            try:
                form_list.remove(self.password_form)
            except ValueError:
                pass

        return form_list

    def get_context_data(self, *args, **kwargs):
        self.get_form()
        ctx = super(SelfProfileEdit, self).get_context_data(
            user_email_form=self.user_email_form,
            password_form=self.password_form,
            billinginfo_form=self.billinginfo_form,
            *args, **kwargs)
        pathToJpg = self.request.user_profile.public.get('avatar').name
        size ="48x48"
        url = "?source={}.48x48_q85_crop.jpg&size={}&env={}".format(pathToJpg,size, settings.THUMBNAIL_SERVER_ENV)
        salt = generate_salt()
        signer = Signer(salt=salt)
        signature_components = signer.sign(url).split(':')
        url = url + "&key=" + salt + ":" + signature_components[1]
        full_thumb_url = settings.THUMBNAIL_SERVER_URL + url
        ctx['full_thumb_url'] = full_thumb_url
        ctx['THUMBNAIL_SERVER_URL'] = settings.THUMBNAIL_SERVER_URL
        print("Profileeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee")
        print(full_thumb_url)
        print("Profileeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee")
        return ctx

    def form_valid(self, form):
        forms_valid = True
        if not self.user_email_form.is_valid():
            forms_valid = False
        if self.request.POST.get('change-password'):
            if not self.password_form.is_valid():
                forms_valid = False
        if not self.billinginfo_form.is_valid():
            forms_valid = False

        if not forms_valid:
            return self.form_invalid(form)
        else:
            self.user_email_form.save()
            self.billinginfo_form.save()

            if self.request.POST.get('change-password'):
                self.password_form.save()

        return super(SelfProfileEdit, self).form_valid(form)

    def get_json_details(self, details):
        """
        Add details about the profile which was just edited to the JSON
        details.
        """
        json_details = self.object.serialize()
        json_details['is_admin'] = self.object.is_admin()
        # Override the default edit_url for own profile.
        json_details['edit_url'] = reverse('client-self-profile-edit')

        json_details.update(super(SelfProfileEdit, self)
                            .get_json_details(details))
        return json_details


class ProfileAvatarUpload(generic.View):
    """
    View for uploading an avatar.
    Accepts optional `pk` keyword argument specifying a ClientProfile PK.
    If `pk` kwarg is not present, updates the current logged in profile.
    """

    def post(self, request, *args, **kwargs):
        """
        Check the avatar is a valid image, then save it.

        Always returns a JSON response.
        """
        if not request.user.is_authenticated:
            return JSONResponse(request, success=False,
                details={'reason': _('Not logged in.')})
        profile_pk = self.kwargs.get('pk', None)
        if not profile_pk:
            profile = request.user_profile
        else:
            try:
                profile = account_models.ClientProfile.objects\
                    .get(pk=profile_pk)
            except account_models.ClientProfile.DoesNotExist:
                return JSONResponse(request, success=False,
                    details={'reason': _('Invalid pk.')})

        form = modelform_factory(account_models.ClientProfile,
                                 fields=('avatar',))(
                                     data=request.POST,
                                     files=request.FILES)
        if not form.is_valid():
            return JSONResponse(request, success=False,
                details=form.errors)
        profile.avatar = form.cleaned_data['avatar']
        profile.save()
        if profile.avatar:
            details = {'url': profile.avatar.url,
                       'id': profile.pk}
        else:
            details = None
        return JSONResponse(request, details=details)


class EditExternalProfile(AJAXFormMixin,
                          core_views.PermissionMixin,
                          generic.UpdateView):
    """
    Edit an external person
    """
    permission = 'edit'
    template_name = 'manage/external_user_edit.html'
    form_class = ExternalBillingInfoForm
    ajax_redirect = False

    def get_success_url(self):
        return reverse('profile-list')

    def get_form_kwargs(self, **kwargs):
        kwargs = super(EditExternalProfile, self).get_form_kwargs(**kwargs)
        kwargs['client'] = self.request.awarnys_client
        return kwargs

    def get_queryset(self, *args, **kwargs):
        return enterprise_models.BillingInfo.objects\
            .filter(client=self.request.awarnys_client)\
            .filter(is_company=False)\
            .filter(object_id=None)\
            .filter(content_type_id=None)

    def get_json_details(self, details):

        json_details = {
            'pk': self.object.pk,
            'name': self.object.name,
            'email': self.object.billing_email,
            'address': self.object.billing_address
        }

        json_details.update(super(EditExternalProfile, self)
            .get_json_details(details))

        return json_details

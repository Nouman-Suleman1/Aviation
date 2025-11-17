from django import forms
from django.utils.translation import gettext_lazy as _

from aviation.apps.attachmentsform import forms as attachments_forms
from aviation.apps.enterprise import models as enterprise_models
from aviation.apps.track.forms import TrackedObjectForm
from aviation.apps.track import models


class AircraftForm(attachments_forms.AttachmentsFormMixin, TrackedObjectForm):
    """
    Aircraft specific form.

    Aircraft can have attachments, so this form subclasses TrackedObject
    and adds the attachments form mixin.
    """
    attachments = attachments_forms.AttachmentsField(required=False)
    all_filenames = forms.CharField(widget=forms.HiddenInput, required=False)
    delete = forms.BooleanField(required=False)

    class Meta(TrackedObjectForm.Meta):
        fields = ('title', 'active', 'owner') + \
                 models.TRACKED_OBJECT_FIELDS

    def __init__(self, *args, **kwargs):
        if not 'category' in kwargs:
            kwargs['category'] = models.Category.objects.get(slug='aircraft')
        super(AircraftForm, self).__init__(*args, **kwargs)

        client = kwargs['client']

        self.fields['title'].required = False
        if not self.instance.pk:
            del self.fields['active']

        field = self.fields.get('owner')
        if self.request:
            if self.request.awarnys_service_level.has_invoicing:
                field.error_messages = {'required': 'Please enter an owner.'}
                field.required = True

        if self.instance.pk and self.instance.owner:
            includes = [self.instance.owner.pk]
        else:
            includes = []
        field.queryset = (enterprise_models.Company.objects
                          .active_for_client(client, include=includes).order_by('name'))

        field = self.fields.get('rate')
        if self.request:
            if self.request.awarnys_service_level.has_invoicing:
                field.error_messages = {
                    'required': 'Please enter a rate.',
                    'max_whole_digits': 'Please enter a rate less than $10,000.00.',
                    'max_digits': 'Please enter a rate less than $10,000.00.'
                }
                field.required = True

        field = self.fields.get('tail_number')
        field.error_messages = {'required': 'Please enter a tail number.'}
        field.required = True

        field = self.fields.get('make')
        field.error_messages = {'required': 'Please enter a make.'}
        field.required = True

        field = self.fields.get('model')
        field.error_messages = {'required': 'Please enter a model.'}
        field.required = True

        field = self.fields.get('serial_number')
        field.error_messages = {'required': 'Please enter a serial number.'}
        field.required = True

    #        field = self.fields.get('engine_hours')
    #        field.widget = forms.TextInput()
    #        field.required = False

    #        field = self.fields.get('carrying_capacity')
    #        field.widget = forms.TextInput()
    #        field.required = False

    #        field = self.fields.get('fuel_capacity')
    #        field.widget = forms.TextInput()
    #        field.required = False

    def clean(self):
        super(AircraftForm, self).clean()

        make = self.cleaned_data.get('make')
        model = self.cleaned_data.get('model')
        tail_number = self.cleaned_data.get('tail_number')
        if not any([make, model, tail_number]):
            raise forms.ValidationError(_("You must specify either the make, "
                                          "model, or tail number of this aircraft."))

        return self.cleaned_data

    def save(self, *args, **kwargs):
        # AttachmentsFormMixin is returning a tuple of attachments added /
        # deleted. We don't care for now so we'll just return the instance like
        # is expected from a sensible ModelForm.
        super(AircraftForm, self).save(*args, **kwargs)
        return self.instance

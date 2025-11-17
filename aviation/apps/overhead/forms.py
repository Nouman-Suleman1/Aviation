#!/usr/bin/env python
from django import forms

from aviation.apps.attachmentsform import forms as attachments_forms
from aviation.apps.track.forms import TrackedObjectForm
from aviation.apps.track import models

# pylint: disable=E1102


class OverheadForm(attachments_forms.AttachmentsFormMixin, TrackedObjectForm):
    """
    Overhead specific form.
    """

    class Meta(TrackedObjectForm.Meta):
        fields = ('title', 'description', 'active') +\
            models.TRACKED_OBJECT_FIELDS

    def __init__(self, request, *args, **kwargs):
        if not 'category' in kwargs:
            kwargs['category'] = models.Category.objects.get(slug='overhead')
        super(OverheadForm, self).__init__(request, *args, **kwargs)

        if not self.instance.pk:
            del self.fields['active']

        field = self.fields.get('title')
        field.error_messages = {'required': 'Please enter an overhead group name.'}
        field.required = True

        field = self.fields.get('description')
        field.widget = forms.TextInput()
        field.error_messages = {'required': 'Please enter an overhead description.'}
        field.required = True

    def clean(self):
        super(OverheadForm, self).clean()
        return self.cleaned_data

    def save(self, *args, **kwargs):
        super(OverheadForm, self).save(*args, **kwargs)
        return self.instance

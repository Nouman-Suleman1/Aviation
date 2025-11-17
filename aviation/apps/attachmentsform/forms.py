# pylint: disable=E1101
import uuid

from django import forms
from django.contrib.contenttypes.models import ContentType
from django.db.models.query_utils import Q
from django.template.loader import render_to_string
from django.forms.utils import flatatt
from django.utils.safestring import mark_safe
from django.utils.datastructures import MultiValueDict
from django.http import QueryDict

from aviation.apps.attachmentsform.models import Attachment, Placeholder


def _soft_int(value):
    """
    Return the integer representation of a value if possible, otherwise just
    return the value unaltered.
    """
    try:
        return int(value)
    except (TypeError, ValueError):
        return value


def get_attachments(obj, placeholder_key):
    """
    Get the attachments to an object including any temporary attachments linked
    to the associated Placeholder model.
    """
    filter_ = Q()

    object_id = obj and obj.pk
    if object_id:
        obj_ct = ContentType.objects.get_for_model(obj)
        filter_ |= Q(content_type=obj_ct, object_id=object_id)

    if placeholder_key:
        try:
            placeholder = Placeholder.objects.get(key=placeholder_key)
        except Placeholder.DoesNotExist:
            pass
        else:
            placeholder_ct = ContentType.objects.get_for_model(Placeholder)
            filter_ |= Q(content_type=placeholder_ct, object_id=placeholder.pk)

    if not filter_:
        return Attachment.objects.none()

    return Attachment.objects.filter(filter_)


class AttachmentsWidget(forms.Widget):

    def value_from_datadict(self, data, files, name):
        """
        Given a dictionary of data and this widget's name, returns the value
        of this widget. Returns None if it's not provided.
        """
        placeholder_key = data.get('%s-placeholder' % name)

        # Get the files, removing them from the dict to avoid them getting
        # saved twice if this method is used more than once (which it usually
        # is if the form has a validation error).
        if isinstance(files, MultiValueDict):
            new_uploads = files.getlist(name)
            files.setlist(name, [])
        else:
            new_uploads = []
            if name in files:
                new_uploads.append(files.pop(name))
        if new_uploads:
            if not placeholder_key:
                placeholder_key = uuid.uuid4().hex
                # Somewhat hacky, but we need to reference this later if
                # value_from_datadict is used again.
                data['%s-placeholder' % name] = placeholder_key
            placeholder = Placeholder.objects.get_or_create(
                key=placeholder_key)[0]
            for f in new_uploads:
                Attachment.objects.create(
                    attachment_file=f,
                    attached_to=placeholder,
                    uploaded_by=self.request.user)

        if isinstance(data, MultiValueDict):
            delete_pks = data.getlist('%s-delete' % name)
        else:
            delete_pks = []
            if name in data:
                delete_pks.append(data[name])

        return delete_pks, placeholder_key

    def render(self, name, value, attrs=None, renderer=None):
        """
        Render the attachments using the ``forms/input_file.html`` template.
        """
        if not value:
            value = ((), None)
        delete_pks, placeholder_key = value
        attachments = get_attachments(self.instance, placeholder_key)
        if self.filter_attachments:
            attachments = self.filter_attachments(attachments)
        if delete_pks:
            delete_pks = list(map(_soft_int, delete_pks))
        else:
            delete_pks = []
        attrs = attrs or {}
        # Use a 'multi' HTML class by default.
        if not 'class' in attrs and not 'class' in self.attrs:
            attrs['class'] = 'multi'
        final_attrs = self.build_attrs(attrs, extra_attrs={'type': 'file', 'name': name})
        return render_to_string('forms/input_file.html', {
            'attachments': attachments, 'delete_pks': delete_pks,
            'name': name, 'attrs': mark_safe(flatatt(final_attrs)),
            'placeholder_key': placeholder_key})

    def _has_changed(self, initial, data):
        if data:
            if data[0] or data[1]:
                return True
        return False


class AttachmentsField(forms.Field):
    """
    A field which allows multiple attachments to be generically saved to an
    object.
    """
    widget = AttachmentsWidget

    def _get_request(self):
        return self._request

    def _set_request(self, value):
        self._request = value
        self.widget.request = value

    request = property(_get_request, _set_request)

    def _get_instance(self):
        return self._instance

    def _set_instance(self, value):
        self._instance = value
        self.widget.instance = value

    instance = property(_get_instance, _set_instance)

    def _get_filter_attachments(self):
        return self._filter_attachments

    def _set_filter_attachments(self, value):
        self._filter_attachments = value
        self.widget.filter_attachments = value

    filter_attachments = property(_get_filter_attachments,
        _set_filter_attachments)

    def clean(self, value):
        if not value:
            value = ((), None)

        if self.required:
            delete_pks, placeholder_key = value
            attachments = get_attachments(self.instance, placeholder_key)
            if self.filter_attachments:
                attachments = self.filter_attachments(attachments)
            if delete_pks:
                # Exclude the delete_pks
                attachments = attachments.exclude(pk__in=delete_pks)
            if not attachments.count():
                raise forms.ValidationError(self.error_messages['required'])

        return value


class AttachmentsFormMixin(object):
    """
    Mixin for a ModelForm which has an AttachmentsField.

    Warning: the save method when using this mixin returns a tuple of
    attachments added and deleted. You probably don't want to do this (or at
    least you'll want to override it to return self.instance after doing
    something with these attachments).
    """

    def __init__(self, request, data=None, files=None, filter_attachments=None,
            *args, **kwargs):
        """
        Annotate all AttachmentsField fields with request data and a reference
        to the current instance.
        """
        # We need a mutable copy of data and files so that AttachmentsWidget
        # can pop the files out after it has used them
        # (avoiding double-entry of files on an invalid form) and record the
        # placeholder_key in data.
        self.request = request
        if isinstance(data, QueryDict) and not data._mutable:
            data = data.copy()
        if isinstance(files, QueryDict) and not files._mutable:
            files = files.copy()
        super(AttachmentsFormMixin, self).__init__(
            data=data, files=files, *args, **kwargs)
        for field in list(self.fields.values()):
            if isinstance(field, AttachmentsField):
                field.request = request
                field.instance = self.instance
                field.filter_attachments = filter_attachments
        self.filter_attachments = filter_attachments

    def save(self, commit=True, *args, **kwargs):
        obj = super(AttachmentsFormMixin, self).save(
            commit=commit, *args, **kwargs)

        def save_attachments():
            self.added_attachments = []
            self.deleted_attachments = []
            for name, field in self.fields.items():
                if isinstance(field, AttachmentsField):
                    added, deleted = self.add_and_delete_attachments(obj, name)
                    self.added_attachments.extend(added)
                    self.deleted_attachments.extend(deleted)

        if commit:
            save_attachments()
        else:
            base_save_m2m = self.old_save_m2m

            def save_m2m():
                base_save_m2m()
                save_attachments()

            self.save_m2m = save_m2m

        return obj

    def add_and_delete_attachments(self, obj, name):
        delete_pks, placeholder_key = self.cleaned_data[name]

        attachments = get_attachments(obj, placeholder_key)
        if self.filter_attachments:
            attachments = self.filter_attachments(attachments)

        # First, delete any attachments marked for deletion.
        deleted_attachments = list(attachments.filter(id__in=delete_pks))
        attachments.filter(id__in=delete_pks).delete()

        # Next, link any attachments which linked to a placeholder with the
        # actual object itself.
        new_attachments = []
        if placeholder_key:
            placeholder_ct = ContentType.objects.get_for_model(Placeholder)
            for attachment in attachments.filter(content_type=placeholder_ct):
                attachment.replace_attached_to(obj)
                new_attachments.append(attachment)

            # Finally, delete the placeholder.
            Placeholder.objects.filter(key=placeholder_key).delete()

        return (deleted_attachments, new_attachments)


class AttachmentsModelForm(AttachmentsFormMixin, forms.ModelForm):
    attachments = AttachmentsField(required=False)

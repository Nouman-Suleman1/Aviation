from actstream import action
from django.db import models
from django.forms import DecimalField
from django.utils.encoding import force_str as force_text

from aviation.apps.location.models import Location
from aviation.apps.track.templatetags.row_tags import currency
from aviation.apps.core.utils import info


def changed_value(form, field_name, pretty_name=None, value_is_pk=False,
                  model_for_value=None):
    """
    Return a JSON-friendly dictionary of the changed value of a form field.
    """
    form_field = form.fields[field_name]
    value = form.initial.get(field_name, form_field.initial)
    choices = getattr(form_field.widget, 'choices', None)

    def display_value(value):
        if not value:
            return None

        if value_is_pk:
            value_instance = getattr(form.instance, field_name)
            if value_instance:
                value = value_instance.__class__.objects.get(pk=value)
            else:
                value = model_for_value.objects.get(pk=value)

        else:
            if not choices:
                # For now it's good enough to assume all decimal fields are
                # currency.
                if isinstance(form.fields[field_name], DecimalField):
                    return currency(value)
                return value
            for key, choice in choices:
                if isinstance(choice, (tuple, list)):  # optgroup
                    choice_dict = dict(choice)
                    if value in choice_dict:
                        value = choice_dict[value]
                        if key:
                            value = '%s > %s' % (key, value)
                        break
                elif key == value:
                    value = dict(form_field.widget.choices).get(value, value)
                    break
        return str(value)

    new_value = form.cleaned_data[field_name]
    if isinstance(new_value, models.Model) and value_is_pk:
        new_value = new_value.id
    elif isinstance(new_value, models.Model):
        new_value = str(info(new_value))
    if pretty_name is None:
        pretty_name = form_field.label or field_name
    return {
        'name': str(pretty_name),
        'old_value': display_value(value),
        'new_value': display_value(new_value),
    }


def changed_data(form, formset=False):
    """
    Return a generator of cleaned form's fields that changed.

    Django's field changing check doesn't work as well as it could - it checks
    the underlying widgets because it doesn't want to assume that the form
    validates. It's better to check against cleaned_data compared to initial
    value directly if possible.
    """
    for field_name in form.changed_data:
        if formset and field_name == 'ORDER':
            continue
        if field_name in form.initial:
            initial = form.initial[field_name]
        else:
            initial = form.fields[field_name].initial
        if initial != form.cleaned_data[field_name]:
            yield field_name


class RecordChanges(object):
    """
    A view mixin to record changes to an object via a form and/or formset.
    """

    def record_changes(self, form, formset=None, formset_item_name=None):
        """
        Record changes made to ``self.object``.
        """
        data = []
        for changed in changed_data(form):
            data.append(changed_value(form=form, field_name=changed))

        if formset:
            related_changes = []
            deleted_forms = formset.deleted_forms
            for form in formset.forms:
                change = {}
                if form in deleted_forms:
                    change['verb'] = 'delete'
                elif form.has_changed():
                    field_changes = []
                    for changed in changed_data(form, formset=True):
                        # special case for the trip leg location fields
                        use_pk = True if 'location' in changed else False
                        model_for_value = \
                            Location if 'location' in changed \
                                else None
                        value = changed_value(
                            form=form,
                            field_name=changed,
                            value_is_pk=use_pk,
                            model_for_value=model_for_value)
                        field_changes.append(value)
                    if field_changes:
                        change['verb'] = (
                            'update' if form.instance.pk
                            else 'create')
                        change['changes'] = field_changes
                if change:
                    if form.instance.pk:
                        change['name'] = force_text(info(form.instance))
                    elif formset_item_name:
                        change['name'] = force_text(formset_item_name)
                    related_changes.append(change)

        action_data = {}
        if data:
            action_data['changes'] = data
        if related_changes:
            action_data['related_changes'] = related_changes
        if action_data:
            action.send(
                self.request.user_profile, verb='update',
                action_object=self.object, data=action_data)

# Functional alternative to the RecordChanges mixin:
def record_changes(request, obj, form, formset=None, formset_item_name=None):
    """
    Record changes made to an object via a form and/or formset in an FBV.
    
    :param request: The HTTP request object
    :param obj: The object being modified
    :param form: The form associated with the object
    :param formset: (Optional) The formset for related objects
    :param formset_item_name: (Optional) A name for the formset item
    :return: None
    """
    data = []
    for changed in changed_data(form):
        data.append(changed_value(form=form, field_name=changed))

    related_changes = []
    if formset:
        deleted_forms = formset.deleted_forms
        for form in formset.forms:
            change = {}
            if form in deleted_forms:
                change['verb'] = 'delete'
            elif form.has_changed():
                field_changes = []
                for changed in changed_data(form, formset=True):
                    use_pk = 'location' in changed
                    model_for_value = Location if 'location' in changed else None
                    value = changed_value(
                        form=form,
                        field_name=changed,
                        value_is_pk=use_pk,
                        model_for_value=model_for_value
                    )
                    field_changes.append(value)
                if field_changes:
                    change['verb'] = 'update' if form.instance.pk else 'create'
                    change['changes'] = field_changes
            if change:
                if form.instance.pk:
                    change['name'] = force_text(info(form.instance))
                elif formset_item_name:
                    change['name'] = force_text(formset_item_name)
                related_changes.append(change)

    action_data = {}
    if data:
        action_data['changes'] = data
    if related_changes:
        action_data['related_changes'] = related_changes
    if action_data:
        action.send(
            request.user_profile,
            verb='update',
            action_object=obj,
            data=action_data
        )

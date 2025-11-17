from django import forms
from django.forms.models import fields_for_model


class ArbitraryModelForm(forms.ModelForm):
    """
    A model form that avoids the requirement of the explicit assignment of a
    model class to ``Meta`` if an instance is passed.
    """

    def __init__(self, *args, **kwargs):
        """
        Dynamically build the fields from the instance class if no model class
        was explicitly provided.
        """
        super(ArbitraryModelForm, self).__init__(*args, **kwargs)
        if not self._meta.model:
            self.fields.update(fields_for_model(model=self.instance.__class__,
                fields=self._meta.fields, widgets=self._meta.widgets))

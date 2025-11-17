# api/resources/v1_1.py
from django.forms import ModelForm

from aviation.apps.identities.models import Identity


class AvatarPhotoForm(ModelForm):
    class Meta:
        model = Identity
        fields = ('avatar',)

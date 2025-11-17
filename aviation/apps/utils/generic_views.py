"""
Helper views in addition to Django's built in generic class based views.
"""
from django.views import generic


class AddOrEditView(generic.UpdateView):

    def get_object(self, *args, **kwargs):
        pk = self.kwargs.get(self.pk_url_kwarg)
        slug = self.kwargs.get(self.slug_url_kwarg)
        if pk is None and slug is None:
            return None
        return super(AddOrEditView, self).get_object(*args, **kwargs)

from django.views import generic
from aviation.apps.account import views as core_views


class Detail(core_views.ObjPermissionMixin, generic.TemplateView):
    """

    """
    permission = 'edit'
    template_name = 'subscriptions/index.html'

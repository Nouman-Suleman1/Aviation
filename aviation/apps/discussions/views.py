"""
Discussion Views.
"""
from django import http
from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse_lazy
from django.template.loader import render_to_string
from django.views import generic
from jsonit.views import AJAXMixin, AJAXFormMixin

from aviation.apps.account import views as core_views
from aviation.apps.discussions import forms, models, utils
from aviation.apps.core.utils import info


class BaseDiscussionViewMixin(core_views.ObjPermissionMixin):
    """
    A mixin for discussion detail views which ensures the user has permission
    to the discussion.

    The :attr:`permission` attribute defaults to ``'view'`` (and this is the
    permission to the related object, not the discussion itself) -- change it
    to use a different permission when checking the user's profile.
    """
    permission = 'view'
    success_url = reverse_lazy('dashboard-dashboard')
    model = models.Discussion

    def check_permission(self, obj=None, *args, **kwargs):
        """
        The permission check is against the discussed object,
        not the discussion itself.
        """
        if obj:
            obj = obj.attached_to
        return super(BaseDiscussionViewMixin, self).check_permission(
            obj=obj, *args, **kwargs)

    def get_success_url(self):
        """
        Use the related object's ``get_absolute_url`` method if possible, or
        fall back to using the :attr:`success_url`.
        """
        obj = getattr(self.object, 'attached_to', None)
        obj_info = info(obj)
        if hasattr(obj_info, 'detail_url'):
            return obj_info.detail_url()
        return self.success_url


class Add(AJAXFormMixin, BaseDiscussionViewMixin, generic.CreateView):
    """
    A view for adding a comment to a discussion.
    """
    form_class = forms.DiscussionForm
    template_name = 'discussions/discussion_form.html'
    ajax_redirect = False
    permission = 'view'

    def post(self, request, **kwargs):
        self.attached_ctype = kwargs.get('ctype')
        self.attached_pk = kwargs.get('pk')
        return super(Add, self).post(request, **kwargs)

    def get(self, request, **kwargs):
        self.attached_ctype = kwargs.get('ctype')
        self.attached_pk = kwargs.get('pk')
        return super(Add, self).get(request, **kwargs)

    def get_form(self, *args, **kwargs):
        attached_type = ContentType.objects.get(pk=self.attached_ctype)
        self.attached_to = attached_type.get_object_for_this_type(
            pk=self.attached_pk)

        form = super(Add, self).get_form(*args, **kwargs)

        # Ensure profile has permission on the target object.
        if not self.check_permission(form.instance):
            raise http.Http404
        self.form = form
        return form

    def get_form_kwargs(self, **kwargs):
        kwargs = super(Add, self).get_form_kwargs(**kwargs)
        kwargs.update({
            'profile': self.request.user_profile,
            'attached_to': self.attached_to,
        })
        return kwargs

    def get_json_details(self, details):
        """
        Return the HTML snippet for the comment on AJAX Response.
        """
        if not self.form.is_valid():
            json_details = {
                'status': 'error',
                'status_code': 400
            }
        else:
            self.template_name = 'discussions/includes/comment.html'
            ancestor_id, is_reply = self.object.get_ancestor_info()
            parent = self.object.get_parent()
            parent_id = parent.pk if not parent.is_root() else None
            json_details = {
                'ancestor_id': ancestor_id,
                'parent_id': parent_id,
                'is_reply': is_reply,
                'id': self.object.id,
                'comment_snippet':
                render_to_string(self.template_name,
                                 {'comment': self.object,
                                  'request': self.request,
                                  'profile': self.request.user_profile,
                                  'STATIC_URL': settings.STATIC_URL,
                                  }),
            }
        json_details.update(super(Add, self).get_json_details(details))
        return json_details


class Complete(AJAXMixin, BaseDiscussionViewMixin, generic.CreateView):
    """
    Complete a discussion and/or mark a todo complete.
    """
    ajax_redirect = False
    template_name = 'discussions/includes/comment.html'
    fields = '__all__'
    errors = False

    def post(self, request, **kwargs):
        """
        Posting means user is acknowledging a directed comment
        or marked a directed to-do as complete.
        """
        discussion = self.get_object()
        completing_profile = self.request.user_profile

        # Set self.object so that self.get_success_url() can reference.
        self.object, self.errors = utils.complete_discussion(
            discussion, completing_profile)

        return super(Complete, self).post(request, **kwargs)

    def get_json_details(self, details):
        self.object = self.get_object()
        if self.errors:
            json_details = {
                'id': self.object.id,
                'status_code': 400,
                'status': 'error',
            }
        else:
            json_details = {
                'id': self.object.id,
                'completed_by': str(self.object.completed_by),
                'comment_snippet':
                render_to_string(self.template_name,
                                 {'comment': self.object,
                                  'request': self.request,
                                  'STATIC_URL': settings.STATIC_URL,
                                  }),
            }
        json_details.update(
            super(Complete, self).get_json_details(details))
        return json_details

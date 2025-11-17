"""
Discussions models.
"""
from actstream import action
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.urls import reverse
from django.db import models
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _
from treebeard.mp_tree import MP_Node

from aviation.apps.account.models import ClientProfile
from aviation.apps.discussions.managers import DiscussionManager, DiscussionQuerySet


class Discussion(MP_Node):
    """
    Discussions model
    """
    profile = models.ForeignKey(ClientProfile,
                                related_name='created_discussions', on_delete=models.PROTECT)
    date_submitted = models.DateTimeField(default=now)
    comment = models.TextField(_('Comment'))
    # target object
    content_type = models.ForeignKey(ContentType, related_name='discussions', on_delete=models.PROTECT)
    object_id = models.PositiveIntegerField()
    attached_to = GenericForeignKey('content_type', 'object_id')
    # ToDo fields
    date_due = models.DateField(null=True, blank=True)
    completed_by = models.ForeignKey(ClientProfile, null=True, blank=True,
                                     related_name='completed_discussions', on_delete=models.PROTECT)
    date_completed = models.DateTimeField(null=True, blank=True)
    system_comment = models.IntegerField(null=True, blank=True)

    objects = DiscussionQuerySet().as_manager()

    class Meta:
        app_label = 'discussions'
        ordering = ('path', )

    def __unicode__(self):
        return self.comment

    def __str__(self):
        return self.comment

    def save(self, commit=True, *args, **kwargs):

        super(Discussion, self).save(*args, **kwargs)

        # only want new Action if Discussion is not root_node
        if not self.is_root():
            action.send(
                self.profile,
                verb='add-comment',
                action_object=self.attached_to)

        return self

    @property
    def is_system_comment(self):
        """ Return True if this is a system_comment """
        return bool(self.system_comment)

    @property
    def is_todo(self):
        """ Return True if this is a To-Do """
        return bool(self.date_due)

    @property
    def is_completed(self):
        """ Return True if this is a completed To-Do """
        return bool(self.date_completed) & self.is_todo

    def object_type_for_object(self, obj):
        label = getattr(obj, 'discussion_type_label', '')
        return label

    def get_ancestor_info(self):
        """
        Return a pair containing:
        1. the ID of the comment node that represents:
            * The Discussion root node if this is a top-level comment
            * The top-level ancestor if this is a reply comment
        2. True if the discussion is a reply.
        """
        if self.depth == 2:  # top level Discussion (but not "root node")
            return (self.get_parent().id, False)
        else:
            for ancestor in self.get_ancestors():
                if ancestor.depth == 2:
                    return (ancestor.id, True)

    def get_mentions(self):
        return self.mentions.all()

    def get_reply_url(self):
        """
        Return the URL used to reply to this Discussion.
        """
        content_obj_type_id = \
            ContentType.objects.get_for_model(self.attached_to).id
        reply_url = reverse('discussion-add', kwargs={
            'ctype': content_obj_type_id,
            'pk': self.attached_to.id})
        return reply_url

    def get_permission_client(self, user):
        return self.profile.client

    def serialize(self):
        attached_to = self.object_type_for_object(self.attached_to)
        mentions = [m.serialize() for m in self.get_mentions()]
        completed_by = self.completed_by.serialize()\
            if self.completed_by else None

        ancestor_id, is_reply = self.get_ancestor_info()
        parent = self.get_parent()
        parent_id = parent.pk if not parent.is_root() else None

        return {
            'id': self.id,
            'profile': self.profile.serialize(),
            'date_submitted': self.date_submitted,
            'comment': self.comment,
            'mentions': mentions,
            'attached_type': attached_to,
            'attached_id': self.object_id,
            'date_due': self.date_due,
            'completed_by': completed_by,
            'date_completed': self.date_completed,
            'ancestor_id': ancestor_id,
            'is_reply': is_reply,
            'parent_id': parent_id
        }


class Mention(models.Model):
    class Meta:
        app_label = 'discussions'

    """
    Created for each profile mentioned in a Discussion.
    """
    profile = models.ForeignKey(ClientProfile, on_delete=models.PROTECT)
    discussion = models.ForeignKey(Discussion, related_name='mentions', on_delete=models.CASCADE)
    date_cleared = models.DateTimeField(null=True, blank=True)

    def serialize(self):
        return {
            'id': self.id,
            'profile': self.profile.serialize(),
            'date_cleared': self.date_cleared,
        }

    def __unicode__(self):
        return '{} for <{}> {}'.format(self.profile, self.discussion.pk,
                'Not cleared' if not self.date_cleared
                else 'cleared {}'.format(self.date_cleared))

    def __str__(self):
        return '{} for <{}> {}'.format(self.profile, self.discussion.pk,
                'Not cleared' if not self.date_cleared
                else 'cleared {}'.format(self.date_cleared))

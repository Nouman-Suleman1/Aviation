"""
Discussions forms
"""
from django import forms
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from aviation.apps.account import models as account_models
from aviation.apps.discussions import models
from aviation.apps.discussions.utils import MENTIONS_REGEX


class DiscussionForm(forms.ModelForm):
    """
    Discussion comment form.
    """
    parent_id = forms.IntegerField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = models.Discussion
        fields = ('comment', 'date_due')

    def __init__(self, *args, **kwargs):
        profile = kwargs.pop('profile')
        attached_to = kwargs.pop('attached_to')
        system_comment = kwargs.pop('system_comment', None)

        super(DiscussionForm, self).__init__(*args, **kwargs)

        # Set instance variables
        self.instance.profile = profile
        self.instance.attached_to = attached_to
        self.instance.system_comment = system_comment

    def clean(self):
        """
        Ensures that if a value is present for `parent_id`, it represents
        a valid Discussion
        """
        parent_id = self.cleaned_data.get('parent_id')
        if parent_id:
            try:
                parent = models.Discussion.objects.get(pk=parent_id)
            except models.Discussion.DoesNotExist:
                raise forms.ValidationError(
                    "Discussion parent pk:{} does not exist".format(parent_id)
                )
            else:
                # Ensure the specified parent is attached to the same
                # object as the reply.
                content_type=ContentType.objects.get_for_model(
                    self.instance.attached_to)
                if (parent.object_id != self.instance.attached_to.id or
                        parent.content_type != content_type):
                    raise forms.ValidationError(
                        "Discussion parent pk:{} is not valid"
                        .format(parent_id)
                    )
        return self.cleaned_data

    def save(self, *args, **kwargs):
        """
        Adds comment to the discussion via the tree manager.
        Creates notifications for To Do and Mention comments.

        Uses optional `add_mentions` kwarg. Expects a list of
        ClientProfiles which need Mentions on the discussion.
        """
        cd = self.cleaned_data

        if 'parent_id' in cd and cd['parent_id']:
            # This is a reply.
            parent_discussion = models.Discussion.objects.get(
                pk=cd['parent_id'])

            # Clear replier notifications if this is not a todo
            # and not a system comment.
            if not parent_discussion.is_todo and \
                    not parent_discussion.is_system_comment:
                # Handle multiple mentions of same profile.
                mentions = parent_discussion.mentions\
                    .filter(profile=self.instance.profile)
                date_cleared = timezone.now()
                for mention in mentions:
                    mention.date_cleared = date_cleared
                    mention.save()
        else:
            # No "parent" specified so this is not a reply.
            # Get or create a "root" node.
            try:
                parent_discussion = models.Discussion.objects.get(
                    content_type=ContentType.objects.get_for_model(
                        self.instance.attached_to),
                    object_id=self.instance.attached_to.id,
                    depth=1)
            except models.Discussion.DoesNotExist:
                parent_discussion = models.Discussion.add_root(
                    attached_to=self.instance.attached_to,
                    profile=self.instance.profile,
                    comment="ROOT NODE")

        def strip_mention_metadata(match):
            """Update comment content - replace user names with pk tokens."""
            # Make sure ID we're replacing is a client member profile
            # Otherwise users could enter text like "(id:N)" into comments
            # and get any ClientProfile's name back (privacy leak)
            id = match.groups()[0]
            if int(id) not in comment_mentions:
                return ""

            token = "@{{id:{0}}}".format(id)
            return token

        # Obtain comment-text-based profile mentions.
        mentions = MENTIONS_REGEX.findall(cd['comment'])

        # Add explicit-mention profiles, typically specified
        # for system-generated comments.
        if kwargs.get('add_mentions'):
            mentions = list(set(mentions).union(
                [p.id for p in kwargs['add_mentions']]))

        if mentions:
            client_mention_profiles = account_models.ClientProfile.objects \
                .for_client(client=self.instance.profile.client) \
                .filter(pk__in=mentions)
            comment_mentions = {}
            for profile in client_mention_profiles:
                comment_mentions[profile.id] = profile.public['name']

            # Convert the comment text for display (remove mention metadata).
            comment_text = MENTIONS_REGEX.sub(
                strip_mention_metadata, cd['comment'])

        else:
            comment_text = cd.get('comment')

        new_comment = parent_discussion.add_child(
            attached_to=self.instance.attached_to,
            profile=self.instance.profile,
            system_comment=self.instance.system_comment,
            date_due=cd.get('date_due'),
            comment=comment_text,
        )

        if mentions:
            # Create Mention instances.
            for profile in client_mention_profiles:
                models.Mention.objects.create(
                    profile=profile,
                    discussion=new_comment
                )
                # Set collaborator if possible.
                if hasattr(self.instance.attached_to, 'add_collaborator'):
                    # Ensure profile is a collaborator on the object.
                    self.instance.attached_to.add_collaborator(profile)

            setattr(new_comment, 'mentions_info', comment_mentions)

        return new_comment

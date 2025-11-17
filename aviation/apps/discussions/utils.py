import re

from operator import attrgetter

from django.utils import timezone
from django.utils.encoding import force_str as force_text

from aviation.apps.core import utils as core_utils
from aviation.apps.core.utils import Info
from aviation.apps.discussions import models

import logging

logger = logging.getLogger(__name__)

MENTIONS_REGEX = re.compile(
    r'@\{id:(\d+)\}',
    re.DOTALL | re.UNICODE)


class DiscussionInfo(Info):

    @staticmethod
    def match(obj):
        return isinstance(obj, models.Discussion)


def complete_discussion(discussion, profile):
    """
    Via DiscussionResource API or discussions.views.Complete,
    user is acknowledging the directed comment
    or marking the directed to-do as complete.

    When someone completes a Discussion To-Do, all Mentions are cleared
    if the person clearing is the same person who created the To-Do.
    If the person clearing is NOT the person who created the To-Do,
    clear all mentions except for the creator mention (if any). If no
    creator mention exists, add a new one. This informs the creator of
    the To-Do completion.
    """
    errors = False

    if discussion.is_todo and not discussion.is_completed:
        # Completing a todo.
        if hasattr(discussion.attached_to, 'is_collaborator') and \
                not discussion.attached_to.is_collaborator(profile):
            errors = True
        else:
            # If the profile completing the discussion is not
            # the same profile that created the discussion,
            # the creator must have a Mention to ensure they
            # are notified of the completion.
            #
            # This mention may already exist, i.e. the creator
            # may have included themselves in the comment.
            need_creator_mention = \
                profile != discussion.profile

            date_cleared = timezone.now()
            mentions = discussion.mentions.all()
            for mention in mentions:
                if mention.profile == discussion.profile:
                    # Discussion creator already has a Mention,
                    # no need to add another.
                    need_creator_mention = False

                    if profile != discussion.profile:
                        # don't clear notification for the creator!
                        continue

                mention.date_cleared = date_cleared
                mention.save()

            if need_creator_mention:
                discussion.mentions.create(profile=discussion.profile)

            # Mark todo completed.
            discussion.completed_by = profile
            discussion.date_completed = date_cleared
            discussion.save()
    else:
        # Acknowledging directed comment or clearing notification
        # of completed todo.
        mentions = discussion.mentions.filter(profile=profile)
        if not mentions:
            errors = True
        date_cleared = timezone.now()
        for mention in mentions:
            if not mention.date_cleared:
                mention.date_cleared = date_cleared
                mention.save()

    return (discussion, errors)


def clear_all_mentions(discussion, completing_profile):
    """
    Clearing all mentions for a directed comment or todo,
    marking todo complete if necessary.
    """
    errors = False

    if discussion.is_todo and not discussion.is_completed:
        return complete_discussion(discussion, completing_profile)
    else:
        date_cleared = timezone.now()
        mentions = discussion.mentions.all()
        for mention in mentions:
            if not mention.date_cleared:
                mention.date_cleared = date_cleared
                mention.save()

    return (discussion, errors)


def system_directed_discussion(obj, system_comment, sender,
                               recipients=[], date_due=None):
    """
    Create a new Discussion associated with `obj`
    directed towards `recipients`, from `sender`.
    Don't create a new Discussion if same comment exists on same object
    and recipient Mention is uncleared.
    """
    from aviation.apps.discussions.forms import DiscussionForm

    system_comment_index = system_comment[0]
    system_comment_text = system_comment[1]

    new_recipients = []
    for recipient in recipients:
        uncleared = obj.discussions.filter(
            system_comment=system_comment_index,
            mentions__profile=recipient,
            mentions__date_cleared=None
        )
        if not uncleared:
            new_recipients.append(recipient)

    discussion = None
    if new_recipients:
        data = {
            'comment': force_text(system_comment_text),
            'date_due': date_due,
        }
        form = DiscussionForm(
            attached_to=obj,
            profile=sender,
            system_comment=system_comment_index,
            data=data,
        )
        if form.is_valid():
            discussion = form.save(add_mentions=new_recipients)
    return discussion


def remove_and_create_system_directed_discussion(obj, system_comment, sender,
                                                 recipients=[], date_due=None):
    """
    Create a new Discussion associated with `obj`
    directed towards `recipients`, from `sender`.

    If a Discussion with same `system_comment` already exists
    and has not been resolved, remove it and create a new one.
    """
    from aviation.apps.discussions.forms import DiscussionForm

    logger.info('remove_and_create_system_directed_discussion')

    system_comment_index = system_comment[0]
    system_comment_text = system_comment[1]

    uncleared = obj.discussions.filter(
        system_comment=system_comment_index,
        mentions__date_cleared=None
    ).distinct()

    if uncleared:
        logger.info('deleting uncleared')
        uncleared.delete()

    data = {
        'comment': force_text(system_comment_text),
        'date_due': date_due,
    }
    form = DiscussionForm(
        attached_to=obj,
        profile=sender,
        system_comment=system_comment_index,
        data=data,
    )
    if form.is_valid():
        logger.info('valid, saving')
        discussion = form.save(add_mentions=recipients)
    else:
        logger.info('not valid')
        discussion = None
    return discussion


def append_directed_discussions(obj_list, profile):
    """
    Adds `directed_discussions` as attribute on elements of an iterable.
    The added directed discussions have not been cleared by the mentioned
    profile.

    Efficient use of this method with an object queryset calls for use of
    .prefetch_related("discussions__mentions") in the query.
    """
    for obj in obj_list:
        obj.directed_discussions = []
        for discussion in obj.discussions.all():
            # is_root is problematic in loops because a query is made
            # behind the scenes to determine the root node
            # this is a hack to determine 'rootness' by looking at the node's
            # path attribute and see if it looks like a root path
            # (as seen in treebeard/mp_tree.py MP_Node.get_root).
            if not (discussion.path == discussion.path[0:discussion.steplen]):
                if core_utils.actionable_by_profile(discussion, profile):
                    obj.directed_discussions.append(discussion)

        if obj.directed_discussions:
            obj.directed_discussions.sort(key=attrgetter('date_submitted'), reverse=True)

    return obj_list


# Executive Reviewer related functions.
#
# When one person approves, item is approved for all.
# If one person unapproves, item is unapproved for all.

def approve_discussion(discussion, profile, mentions=None):
    """
    Approve the discussion, clearing all mentions
    """
    if mentions is None:
        mentions = discussion.mentions.all()
    date_approved = timezone.now()
    mentions.update(date_cleared=date_approved)
    discussion.completed_by = profile
    discussion.date_completed = date_approved
    discussion.save()


def unapprove_discussion(discussion, mentions=None):
    """
    Unapprove the discussion, resetting cleared mentions.
    """
    if mentions is None:
        mentions = discussion.mentions.all()
    mentions.update(date_cleared=None)
    discussion.completed_by = None
    discussion.date_completed = None
    discussion.save()

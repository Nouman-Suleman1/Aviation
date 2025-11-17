"""
Discussions template tags.
"""
from itertools import groupby

from django import template
from django.contrib.contenttypes.models import ContentType
from aviation.apps.discussions import forms, models
from aviation.apps.discussions.utils import MENTIONS_REGEX

register = template.Library()


@register.simple_tag(takes_context=True)
def get_discussions(context, attached_to):
    """
    This tag returns a queryset of discussions related to a specific
    object to the template context.
    """
    # get root node
    try:
        discussion_root = models.Discussion.objects.get(
            content_type=ContentType.objects.get_for_model(attached_to),
            object_id=attached_to.id,
            depth=1)
    except models.Discussion.DoesNotExist:
        return []

    # Order the comments:
    #   top-level comments are ordered newest first
    #   all reply comments are ordered oldest first relative to
    #     their top-level comment
    all_comments = models.Discussion.get_tree(discussion_root)

    all_mentions = models.Mention.objects \
        .filter(discussion__id__in=[c.id for c in all_comments]) \
        .order_by('discussion__id')

    mentions_map = dict([
        (k, list(g))
        for k, g in groupby(all_mentions, key=lambda x: x.discussion.id)])

    # get the top-level comments
    top_level_comments = [c for c in all_comments if c.depth == 2]
    top_level_comments.sort(key=lambda x: x.date_submitted, reverse=True)

    # get the reply comments
    custom_ordered_list = []
    for top_level_comment in top_level_comments:
        child_comments = [
            (c, {'level': c.depth - 1}) for c in all_comments
            if c.path.startswith(top_level_comment.path)
            and c is not top_level_comment
        ]
        child_comments.sort(key=lambda c: c[0].date_submitted)
        custom_ordered_list.append((top_level_comment, {'level': 1}))
        custom_ordered_list.extend(child_comments)

    # set mentions as an attribute of each comment
    for comment, _ in custom_ordered_list:
        if comment.id in mentions_map:
            mentions_info = mentions_dict(mentions_map[comment.id])
            setattr(comment, 'mentions_info', mentions_info)
        else:
            setattr(comment, 'mentions_info', [])
    return custom_ordered_list


@register.simple_tag(takes_context=True)
def get_discussion_form(context, attached_to, profile):
    """
    This tag adds a discussion form for a particular object
    to the template context.
    """
    return forms.DiscussionForm(profile=profile, attached_to=attached_to)


@register.simple_tag(takes_context=True)
def get_discussion_url(context, attached_to):
    """
    Get the action URL for the comment form.

    This is necessary since we will post directly to the Add view in the
    discussions app.

    Errors, or other issues will generally be handled by javascript, so the
    page will not reload under most circumstances.
    """
    return models.Discussion.objects.get_add_url(attached_to) or ''


@register.simple_tag(takes_context=True)
def markup_mentioned_users(context, comment):
    """
    Accepts a Discussion instance and returns the comment text marked up
    to replace user id tokens with their Profile name wrapped in a <span>
    """
    if not hasattr(comment, 'mentions_info'):
        mentions_info = mentions_dict(comment.mentions.all())
        setattr(comment, 'mentions_info', mentions_info)
    try:
        return MENTIONS_REGEX.sub(
            lambda x:
                '<span class="mentioned-user">@{}</span>'
                .format(comment.mentions_info[int(x.groups()[0])])
                    if int(x.groups()[0]) in comment.mentions_info
                    else "",
            comment.comment
        )
    except Exception:
        return ""


@register.simple_tag(takes_context=True)
def get_mentioned_users(context, comment):
    """
    Accepts a Discussion instance and returns a list of mentioned
    Profiles, ordered by case-insensitive last name, then first name.
    """
    profiles = [m.profile for m in comment.mentions.all()]
    # Sort profiles by last name, then first name
    return case_insensitive_profile_sort(profiles)


def mentions_dict(mentions):
    """
    Returns a dictionary of names keyed by ClientProfile pk.
    """
    return dict([(m.profile.id, m.profile.public['name']) for m in mentions])


def case_insensitive_profile_sort(profile_list):
    """
    Return a list of profiles sorted in last, first order.
    """
    def last_name_first(mention):
        """
        Lowercase name strings, reverse their order, and return
        concatenated result.
        """
        name = mention.public['name'].lower()
        parts = name.split(' ')
        parts.reverse()
        return ''.join(parts)

    decorated_list = [(last_name_first(m), m)
                      for m in profile_list]
    decorated_list.sort()
    return [d[1] for d in decorated_list]

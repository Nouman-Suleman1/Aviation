import datetime

from django.contrib.contenttypes.models import ContentType
from django.db.models import Q

from aviation.apps.core.models import SystemComment
from aviation.apps.discussions import models as discussion_models

import logging

logger = logging.getLogger(__name__)


def get_review_queryset(profile):
    """
    Return all uncleared and recently approved "executive review requested"
    comment mentions for this user.
    """
    initial_queryset = (discussion_models.Mention.objects
                        .filter(
                            profile=profile,
                            discussion__system_comment=
                            SystemComment.EXECUTIVE_REVIEW_REQUESTED[0])
                        .select_related('discussion'))
    today = datetime.date.today()
    recent_date = today - datetime.timedelta(days=2)
    mention_qs = initial_queryset.filter(Q(date_cleared=None) | Q(date_cleared__gte=recent_date)).order_by('-id')[:50]

    return create_serializable_review_queryset(mention_qs)

def get_review_unapproved_count(profile):
    """
    Return all uncleared and recently approved "executive review requested"
    comment mentions for this user.
    """
    today = datetime.date.today()
    recent_date = today - datetime.timedelta(days=2)
    unapproved_count = (discussion_models.Mention.objects
                        .filter(
                            Q(date_cleared=None) |
                            Q(date_cleared__gte=recent_date),\
                            profile=profile,\
                            discussion__system_comment=
                            SystemComment.EXECUTIVE_REVIEW_REQUESTED[0])
                        .count())
    return unapproved_count


def create_serializable_review_queryset(queryset):
    """
    Construct a serializable version of the review queryset
    based on knowledge of the underlying models
    (Mention.Discussion.attached_to)

    This method handles the generic forward relations in
    an efficient manner. It associates the retrieved target
    objects with the appropriate mention discussion so
    that serialization does not cause an extra db hit
    for the target of every mention.
    """
    # Create mapping of Discussion.attached_to content_types
    # to list of matching Discussion.attached_to ids.
    type_pk_map = {}
    for mention in queryset:
        type_pk_map.setdefault(mention.discussion.content_type_id, set())\
            .add(mention.discussion.object_id)

    content_types = ContentType.objects.in_bulk(list(type_pk_map.keys()))

    relations = {}
    for ct, pk_list in list(type_pk_map.items()):
        # Get the model class for this content type.
        ct_model = content_types[ct].model_class()
        # Get all objects for this content type in one query.
        relations[ct] = ct_model.objects.in_bulk(list(pk_list))

    for mention in queryset:
        # Set Mention.Discussion._attached_to_cache so references
        # to mention.discussion.attached_to don't cause a db query.
        try:
            cached_val = relations[mention.discussion.content_type_id]\
                [mention.discussion.object_id]
        except KeyError:
            cached_val = None
        # Setting `_attached_to_cache`
        setattr(mention.discussion, '_attached_to_cache', cached_val)

    return queryset


def get_latest_review(target, profile):
    """
    Returns the latest "executive review requested" Mention for `target`.

    If `profile` is mentioned in the discussion, that Mention
    is returned. Otherwise the first Mention is returned.
    """
    object_type = ContentType.objects.get_for_model(target)

    # get all Executive Review Requested discussions on target
    executive_reviews = discussion_models.Discussion.objects.filter(
        system_comment=SystemComment.EXECUTIVE_REVIEW_REQUESTED[0],
        content_type__pk=object_type.pk,
        object_id=target.pk,
    )
    # get the latest review
    try:
        latest_review = executive_reviews.latest('date_submitted')
        logger.info("Has review")
    except discussion_models.Discussion.DoesNotExist:
        latest_review = None
        logger.info("No review found")

    if latest_review:
        mention_queryset = latest_review.mentions.all()
        if mention_queryset:
            # Set default mention, used if `profile`` not in any mentions.
            mention = mention_queryset[0]
            for m in mention_queryset:
                if m.profile == profile:
                    mention = m
                    break
        else:
            mention = None
    else:
        mention = None
    return mention

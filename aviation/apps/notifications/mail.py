from django.db import DatabaseError
from django.core import mail
from django.contrib.sites.models import Site
from django.utils import timezone
from django.template.loader import render_to_string

from aviation.apps.notifications import models
from aviation.apps.notifications.context_managers import SwitchLanguage


def send_notifications(profile, mail_connection=None):
    """
    Send all pending notification messages to a profile via an email.

    Returns an integer containing the number of messages sent as part of the
    email, or ``None`` if there was nothing to send.

    :param profile: Either a ClientProfile object, or a primary key to a
        profile.
    :param mail_connection: Optional email ``connection`` object (useful when
        sending multiple notification emails at once)
    """
    real_profile = hasattr(profile, 'pk')

    if real_profile:
        profile_id = profile.pk
    else:
        profile_id = profile

    messages = models.Message.objects.queue().filter(profile_id=profile_id)

    if not real_profile:
        messages = messages.select_related('profile')

    try:
        messages = messages.select_for_update(nowait=True)
    except DatabaseError:
        return

    # Check that there are actually some messages to send to this profile.
    if not messages:
        return

    if not real_profile:
        profile = messages[0].profile

    email = profile.public['email']
    if not email:
        return

    # Locking base_url as https. Easy enough to manually change things for
    # local development user testing.
    context = {
        'profile': profile, 'messages': messages,
        'base_url': 'https://{0}/{1}'.format(
            Site.objects.get_current().domain, profile.client.slug)}
    with SwitchLanguage(profile):
        subject = render_to_string('notifications/email_subject.txt')
        # Only take the first line as the subject.
        subject = subject.strip().split('\n', 1)[0]
        text_content = render_to_string(
            'notifications/email_body.txt', context)
        html_content = render_to_string(
            'notifications/email_body.html', context)

    email = mail.EmailMultiAlternatives(
        subject=subject, body=text_content, to=[email],
        connection=mail_connection)
    email.attach_alternative(html_content, 'text/html')
    email.send()

    # Update the sent date, which will close the "select for update"
    # transaction.
    messages.update(date_sent=timezone.now())

    return len(messages)

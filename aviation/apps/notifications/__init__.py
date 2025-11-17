# from django.conf import settings

# from aviation.apps.notifications.models import Message
# from aviation.apps.notifications.mail import send_notifications


# def notify(*args, **kwargs):
#     """
#     A shortcut function to send a notification message to a profile.
#
#     If the ``NOTIFICATIONS_QUEUE_MINS`` setting is set to ``0``, then send the
#     notification email instantly rather than relying on the
#     ``send_notifications`` management command.
#     """
#     message = Message.objects.notify(*args, **kwargs)
#     if not settings.NOTIFICATIONS_QUEUE_MINS:
#         send_notifications(message.profile)

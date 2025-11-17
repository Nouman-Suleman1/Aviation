from django.shortcuts import redirect, render, get_object_or_404
from django.views.decorators.cache import never_cache, patch_cache_control

from aviation.apps.notifications import models
from aviation.apps.account.decorators import client_view


@client_view
@never_cache
def notifications(request):
    """
    Display a list of notifications for a profile.
    """
    messages = models.Message.objects.for_profile(request.user_profile)
    if request.method == 'POST':
        messages.unread().update(read=True)
        return redirect('notifications')
    response = render(request, 'notifications/list.html',
        {'notification_messages': messages})
    # @never_cache doesn't try hard enough, let's stop all caching so clicking
    # @back updates your "read notifications" correctly.
    patch_cache_control(response, no_cache=True)
    patch_cache_control(response, no_store=True)
    return response


@client_view
def notification_url(request, pk):
    """
    Redirect to a notification message's url, marking the message as read.

    If the message does not have a url, the user is redirected back to the
    notifications list page.
    """
    messages = models.Message.objects.for_profile(request.user_profile)\
        .filter(pk=pk)
    message = get_object_or_404(messages)
    if not message.read:
        messages.update(read=True)
    if message.url:
        return redirect(message.url)
    return redirect('notifications')

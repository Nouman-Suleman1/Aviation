from aviation.apps.account import utils


def client(request):
    """
    Add the current client and user's profile to the context (if available).

    """
    context = {}
    client = getattr(request, 'awarnys_client', None)
    profile = getattr(request, 'user_profile', None)
    if client:
        context['client'] = client
    if profile:
        context['profile'] = profile

    user_profiles = utils.get_profiles(request.user)
    context['user_profiles'] = user_profiles
    context['owned_clients'] = [_client for _client in user_profiles
                                if request.user == _client.owner]

    return context

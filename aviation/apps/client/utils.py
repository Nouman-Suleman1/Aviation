from aviation.apps.account import models


def get_legacy_client():
    """
    Returns the legacy [Hosier] client or ``None``
    """
    try:
        return models.Client.objects.get(slug='jerry-hosier')
    except models.Client.DoesNotExist:
        pass

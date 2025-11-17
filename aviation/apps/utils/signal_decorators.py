import inspect
from django.utils.functional import wraps


def disable_for_loaddata(signal_handler):
    """
    A decorator for signal handlers which skips the signal handler running if
    the loaddata management command is being run.

    """

    @wraps(signal_handler)
    def wrapper(*args, **kwargs):
        for fr in inspect.stack():
            if inspect.getmodulename(fr[1]) == 'loaddata':
                return
        return signal_handler(*args, **kwargs)

    return wrapper

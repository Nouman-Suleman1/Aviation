#from django.utils import translation


class SwitchLanguage(object):
    """
    A context manager that switches the translation engine to a profile's
    language (and then back again).
    """

    def __init__(self, profile):
        """
        Record the profile we're dealing with.
        """
        self.profile = profile

    def __enter__(self):
        """
        Record the current language, then activate the profile's language.

        Currently, there isn't a language in the user's identity so this is
        just a placeholder at the moment.
        """
        # self.__current_language = translation.get_language()
        # translation.activate()

    def __exit__(self, type, value, traceback):
        """
        Switch back to the current language.

        Currently, there isn't a language in the user's identity so this is
        just a placeholder at the moment.
        """
        # translation.activate(self.__current_language)

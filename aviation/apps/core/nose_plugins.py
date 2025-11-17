import logging

from nose.plugins import Plugin


class SilenceSouth(Plugin):
    """
    Silence the logging of South DEBUG messages.
    """
    south_logging_level = logging.ERROR

    def configure(self, options, conf):
        super(SilenceSouth, self).configure(options, conf)
        logging.getLogger('south').setLevel(self.south_logging_level)

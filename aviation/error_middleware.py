import logging
import traceback
import sys

from django.utils.deprecation import MiddlewareMixin

log = logging.getLogger(__name__)


class ErrorMiddleware(MiddlewareMixin):
    def process_exception(self, request, exception):
        log.error("\n".join(traceback.format_exception(*sys.exc_info())))
        return None

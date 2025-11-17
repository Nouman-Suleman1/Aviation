from aviation.settings.base import *   # pylint: disable=W0614,W0401
from aviation.settings.base_dirs import *
from aviation.settings.aviation_logging import *  # pylint: disable=W0614,W0401

# Overriding the default behavior from aviation.settings so
# static media ends up in the proper location
VAR_ROOT = "/home/aviation/virtualenv/var"

# Overriding the default behavior from aviation.settings
MEDIA_URL = 'https://s3.amazonaws.com/aviation-staging-static-files/'
THUMBNAIL_MEDIA_URL = 'https://s3.amazonaws.com/aviation-staging-static-files/'

DEBUG = True

INSTALLED_APPS += (
    'storages',
)

DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
AWS_STORAGE_BUCKET_NAME = 'aviation-static-files'
AWS_PRELOAD_METADATA = True
THUMBNAIL_DEFAULT_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'


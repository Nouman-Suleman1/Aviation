import os
from aviation.settings.base import *   # pylint: disable=W0614,W0401
from aviation.settings.base_dirs import *
from aviation.settings.aviation_logging import *  # pylint: disable=W0614,W0401


# Overriding the default behavior from aviation.settings
MEDIA_URL = 'https://s3.amazonaws.com/aviation-static-files/'
THUMBNAIL_MEDIA_URL = 'https://s3.amazonaws.com/aviation-static-files/'

INSTALLED_APPS += (
    'storages',
)

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.memcached.PyMemcacheCache',
        'LOCATION': 'awarnys-prod-cache.rrkzhv.cfg.use1.cache.amazonaws.com:11211',
    }
}

CACHE_MIDDLEWARE_SECONDS = 1800
CACHE_MIDDLEWARE_KEY_PREFIX = ''

# CSRF_COOKIE_DOMAIN = SESSION_COOKIE_DOMAIN = 'aviation.aviation.com'

DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
AWS_STORAGE_BUCKET_NAME = 'aviation-static-files'
AWS_PRELOAD_METADATA = True
THUMBNAIL_DEFAULT_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'

# Backup settings
BACKUP_S3_BUCKET_NAME = 'aviation-prod-backup-v2'

USE_ANALYTICS = True

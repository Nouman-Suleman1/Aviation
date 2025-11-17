import datetime
import os
from datetime import timedelta
# import django

from django.conf.global_settings import *
from aviation.settings.base_dirs import VAR_ROOT, PROJECT_DIR

#==============================================================================
# Generic Django project settings
#==============================================================================

DEBUG = os.environ.get('DEBUG') in ['true', 'True', '1']
THUMBNAIL_DEBUG = DEBUG

# Local time zone for this installation. Choices can be found here:
# http://en.wikipedia.org/wiki/List_of_tz_zones_by_name
# although not all choices may be available on all operating systems.
# If running in a Windows environment this must be set to the same as your
# system time zone.
# TIME_ZONE = 'UTC'
TIME_ZONE = 'America/Denver'
USE_TZ=True

# If you set this to False, Django will make some optimizations so as not
# to load the internationalization machinery.
USE_I18N = True
USE_L10N = False
SHORT_DATE_FORMAT = 'Y-m-d'

LANGUAGE_CODE = 'en'
LANGUAGES = (
    ('en', 'English'),
)

ADMINS = (
    ('Awarnys', 'developer@aviation.com'),
)
MANAGERS = ADMINS

STATICFILES_FINDERS += (
    'compressor.finders.CompressorFinder',
)

MEDIA_URL = '/uploads/'
MEDIA_ROOT = os.path.join(VAR_ROOT, 'www/dev/uploads')

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(VAR_ROOT, 'static')
STATICFILES_DIRS = (
    os.path.join(PROJECT_DIR, 'static'),
)

ROOT_URLCONF = 'aviation.urls'

LOGIN_URL = '/'
LOGOUT_URL = '/identity/logout/'
LOGIN_REDIRECT_URL = '/identity/client/'
LOGOUT_REDIRECT_URL = '/'

AWARNYS_LOGOUT_REDIRECT = '/'

AWARNYS_MAXIMUM_PASSWORD_LENGTH = 4096

# Make this unique, and don't share it with anybody.
SECRET_KEY = 'rvxrnnrqfhgu$q)x92hd1g9i8ym@zhr1j$mv(+_aaab2+7891='

#TEMPLATE_DIRS = (
#    os.path.join(PROJECT_DIR, 'templates'),
#)

#TEMPLATE_CONTEXT_PROCESSORS += (
#    'django.core.context_processors.request',
#    'aviation.apps.core.context_processors.system_version',
#    'aviation.apps.core.context_processors.input_formats',
#    'aviation.apps.account.context_processors.client',
#)

FIXTURE_DIRS = [ os.path.join(PROJECT_DIR, 'fixtures')]

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            os.path.join(PROJECT_DIR, 'templates'),
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'aviation.apps.core.context_processors.system_version',
                'aviation.apps.core.context_processors.input_formats',
                'aviation.apps.account.context_processors.client',
                'django.contrib.auth.context_processors.auth',
                'django.template.context_processors.debug',
                'django.template.context_processors.i18n',
                'django.template.context_processors.media',
                'django.template.context_processors.static',
                'django.template.context_processors.tz',
                'django.contrib.messages.context_processors.messages',
            ],
            'libraries': {
                'easy_thumbnails': 'easy_thumbnails.templatetags.thumbnail',
            },
        },
    },
]

AUTHENTICATION_BACKENDS = (
    'aviation.apps.identities.auth.EmailBackend',
    'aviation.apps.account.auth.ClientPermsBackend',
)

INSTALLED_APPS = (
    'actstream',
    'cachalot',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.humanize',
    'django.contrib.messages',
    'django.contrib.sessions',
    'django.contrib.sites',
    'django.contrib.staticfiles',
    'django_extensions',
    # 'django_mailer',
    'easy_thumbnails',
    'paginav',
    'rest_framework',
    'compressor',
    'sorl.thumbnail',

    'aviation.apps.account',
    'aviation.apps.attachmentsform',
    'aviation.apps.authorization',
    'aviation.apps.category',
    'aviation.apps.client',
    'aviation.apps.collaborate',
    'aviation.apps.companies',
    'aviation.apps.core',
    'aviation.apps.dashboard',
    'aviation.apps.discussions',
    'aviation.apps.enterprise',
    'aviation.apps.execreview',
    'aviation.apps.expenses',
    'aviation.apps.extservices',
    'aviation.apps.financial',
    'aviation.apps.identities',
    'aviation.apps.invoices',
    'aviation.apps.lessees',
    'aviation.apps.location',
    'aviation.apps.marketing',
    'aviation.apps.notifications',
    'aviation.apps.payees',
    'aviation.apps.people',
    'aviation.apps.services',
    'aviation.apps.subscriptions',
    'aviation.apps.track',
    'aviation.apps.trip',
    'aviation.apps.utils',
    'aviation.apps.vehicles',
    'aviation.apps.overhead',
    'aviation.apps.mru_location',
    'aviation.apps.thumbnails',

    'aviation.api.v1_1',
    'aviation.api.v2',

)

MIDDLEWARE = (
    'aviation.error_middleware.ErrorMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'aviation.time_zone_middleware.UserTimeZoneMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'aviation.apps.account.middleware.PathBasedClientMiddleware',

    # Hijacking session-based middleware when API request
    'aviation.api.core.middleware.NoAPILocaleMiddleware',
    'aviation.api.core.middleware.NoAPISessionMiddleware',
    'aviation.api.core.middleware.NoAPIAuthenticationMiddleware',
    'aviation.apps.core.middleware.NoAPIJWTAuthenticationMiddleware',
    'aviation.api.core.middleware.NoAPIMessageMiddleware',
    'aviation.api.core.middleware.NoAPIXViewMiddleware',

    # Custom session middleware
    'aviation.session_middleware.AutoLogout',

    # These middlewares must appear in this order.
    'aviation.apps.account.middleware.ClientMiddleware',
    'aviation.apps.client.middleware.ServiceLevelMiddleware',
    'aviation.apps.account.middleware.LoggingMiddleware',
)

DEFAULT_FROM_EMAIL = 'support@awarnys.com'
SERVER_EMAIL = 'admin@aviation.com'

# Just dump emails to the console.
if 'EMAIL_BACKEND' in os.environ:
    EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND')

if 'EMAIL_HOST' in os.environ:
    EMAIL_HOST = os.environ.get('EMAIL_HOST')
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')
    EMAIL_PORT = os.environ.get('EMAIL_PORT')
    EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS')

ALLOWED_HOSTS = ['*']

SITE_ID = 1

#==============================================================================
# Miscellaneous project settings
#==============================================================================

SYSTEM_NAME = "awarnys"

# Handle session is not Json Serializable
SESSION_SERIALIZER = 'django.contrib.sessions.serializers.PickleSerializer'

# Default number of objects to be returned via Tastypie API.
API_LIMIT_PER_PAGE = 50

# Time to wait before sending non-critical notifications.
NOTIFICATIONS_QUEUE_MINS = 24 * 60

#==============================================================================
# Third party app settings
#==============================================================================

# -----------------------------------------------------------------------------
# easy-thumbnail settings
# -----------------------------------------------------------------------------

THUMBNAIL_SOURCE_GENERATORS = (
    'easy_thumbnails.source_generators.pil_image',
    'aviation.apps.core.source_generators.pgmagick_image',
)

THUMBNAIL_ALIASES = {
    '': {
        'avatar_48': {'size': (48, 48), 'crop': True},
        'avatar_76': {'size': (76, 76), 'crop': True},
    },
    'identities': {
        'avatar': {'size': (48, 48), 'crop': True},
        'avatar_discussion': {'size': (48, 36), 'crop': True},
    },
}

# -----------------------------------------------------------------------------
# AWS Settings
# -----------------------------------------------------------------------------
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
AWS_DEFAULT_ACL = "public-read"

# -----------------------------------------------------------------------------
# Backup Settings
# -----------------------------------------------------------------------------

# must be overridden in development or production settings
BACKUP_S3_BUCKET_NAME = None
BACKUP_GPG_PUBLIC_KEY_LOCATION = '/home/aviation/backup-pub-gpg.key'
BACKUP_S3_ACCESS_KEY = AWS_ACCESS_KEY_ID
BACKUP_S3_SECRET_KEY = AWS_SECRET_ACCESS_KEY

# -----------------------------------------------------------------------------
# activity-stream Settings
# -----------------------------------------------------------------------------
ACTSTREAM_ACTION_MODELS = (
#    'account.ClientProfile',
#    'financial.Transaction',
#    'track.TrackedObject',
#    'invoices.Invoice',
#    'expenses.Expense',
)

AWARNYS_COMPANY_MODEL = 'aviation.apps.enterprise.models.Company'
AWARNYS_LOCATION_MODEL = 'aviation.apps.location.models.Location'

SERVICE_LEVEL_VERTICAL = 'Primary'

NEW_SIGNUP_NOTIFICATION_LIST = [
    'support@awarnys.com',
    'developers@aviation.com'
]

# -----------------------------------------------------------------------------
# Django Rest Framework
# -----------------------------------------------------------------------------
REST_FRAMEWORK = {
    'TEST_REQUEST_DEFAULT_FORMAT': 'json',
    'EXCEPTION_HANDLER': 'aviation.api.exceptions.api_exception_handler',

    'PAGINATE_BY': 10,                 # Default to 10
    'PAGINATE_BY_PARAM': 'page_size',  # Allow client to override, using `?page_size=xxx`.
    'MAX_PAGINATE_BY': 100,            # Maximum limit allowed when using `?page_size=xxx`.
    'DEFAULT_RENDERER_CLASSES': (
        'aviation.api.core.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ),
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=2),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': False,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': False,

    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'VERIFYING_KEY': None,
    'AUDIENCE': None,
    'ISSUER': None,

    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    'USER_AUTHENTICATION_RULE': 'rest_framework_simplejwt.authentication.default_user_authentication_rule',

    'AUTH_TOKEN_CLASSES': (
        'rest_framework_simplejwt.tokens.AccessToken',
    ),
    'TOKEN_TYPE_CLAIM': 'token_type',

    'JTI_CLAIM': 'jti',

    'SLIDING_TOKEN_REFRESH_EXP_CLAIM': 'refresh_exp',
    'SLIDING_TOKEN_LIFETIME': timedelta(minutes=5),
    'SLIDING_TOKEN_REFRESH_LIFETIME': timedelta(days=1),
}
# -----------------------------------------------------------------------------
# SSL Proxying
# -----------------------------------------------------------------------------

# if this header value is set django and middleware will
# treat the request as originating over ssl
# this should be set by a proxy, in our case nginx, that handles tls/ssl
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# -----------------------------------------------------------------------------
# Database
# -----------------------------------------------------------------------------
DATABASES = {
    'default': {
        'ENGINE': os.environ.get('DB_ENGINE'),
        'NAME': os.environ.get('DB_NAME'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASS'),
        'HOST': os.environ.get('DB_HOST'),
        'PORT': os.environ.get('DB_PORT'),
    }
}


# Compressor
COMPRESS_ENABLED = False

# django.setup(l
THUMBNAIL_SERVER_URL= os.environ.get('THUMBNAIL_SERVER_URL',"https://api.awarnys.com/prod/attachments/get-thumbnail")
THUMBNAIL_SERVER_ENV=os.environ.get('THUMBAIL_SERVER_ENV',"prod")
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24 #1 day in seconds

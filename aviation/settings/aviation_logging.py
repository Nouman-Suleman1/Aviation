from pythonjsonlogger import jsonlogger
import os

LOGGING = {
    'version': 1,
    'disable_existing_loggers': True,
    'formatters': {
        'json': {
            '()': jsonlogger.JsonFormatter,
            'format': '%(levelname)s %(asctime)s %(module)s %(message)s'
        },
        'verbose': {
            'format': '%(levelname)s %(asctime)s %(module)s %(message)s'
        },
        'simple': {
            'format': '%(levelname)s %(message)s'
        },
    },
    'handlers': {
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'syslog': {
            'level': 'DEBUG',
            'class': 'logging.handlers.SysLogHandler',
            'formatter': 'json',
            'facility': 'local1',
            'address': '/dev/log',
        }
    },
    'loggers': {
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
        'aviation': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': True,
        },
        'awarnys': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': True,
        },
        'aviation.api': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        }
    },
}

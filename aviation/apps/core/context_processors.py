def system_version(request):
    from django.conf import settings
    from aviation import get_git_tag
    from django import get_version

    system = {}
    system['system_name'] = settings.SYSTEM_NAME
    system['system_version'] = get_git_tag()
    system['django_version'] = get_version()
    return system

def input_formats(request):
    from django.utils.formats import get_format

    formats = {}
    formats['date_input_format'] = get_format('DATE_INPUT_FORMATS')[0]
    return formats
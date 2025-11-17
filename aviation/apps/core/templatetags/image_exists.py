from django import template
from django.conf import settings

register = template.Library()


@register.simple_tag
def thumbnail_image_exists(img_source, avatar=None):
    if img_source is None:
        return "https://aviation.awarnys.com/static/img/avatar.png?source=None"

    return "{}{}{}".format(settings.THUMBNAIL_SERVER_URL, '?source=', avatar, img_source.replace('.48x48_q85_crop.jpg', ''))

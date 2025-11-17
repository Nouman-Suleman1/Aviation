from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.conf import settings
from sorl.thumbnail import get_thumbnail

from .models import Thumbnail


def thumbnail(request, path: str):
    if path.startswith(settings.MEDIA_URL.strip('/')):
        path = path[len(settings.MEDIA_URL.strip('/'))+1:]

    image, created = Thumbnail.objects.get_or_create(image=path)
    width = request.GET.get('width', 100)
    height = request.GET.get('height', 100)
    im = get_thumbnail(image.image, f'{width}x{height}', crop='center', quality=99)

    return HttpResponse(im.read(), content_type='image/jpg')

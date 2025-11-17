import logging
import random
import requests
from django import template
from django.conf import settings
from django.core.signing import Signer
from collections.abc import Iterable
from easy_thumbnails.files import get_thumbnailer
from aviation.apps.core.utils import get_file_path

register = template.Library()
logger = logging.getLogger(__name__)

LETTERS = 'abcdefghijklmnopqrstuvwxyz0123456789'

def generate_salt(length=8):
    """Generate a random salt for signing."""
    return ''.join(random.choice(LETTERS) for _ in range(length))

def sign_url(url):
    """Sign a URL with a salt."""
    salt = generate_salt()
    signer = Signer(salt=salt)
    signature = signer.sign(url).split(':')[1]
    return f"{url}&key={salt}:{signature}"

def build_thumbnail_url(path_to_jpg, size, env, crop=False):
    """Construct the thumbnail URL."""
    crop_suffix = "_q85_crop" if crop else "_q85"
    file_suffix = f"{size}{crop_suffix}.jpg"
    return f"?source={path_to_jpg}.{file_suffix}&size={size}&env={env}"

def fetch_thumbnail_url(test_url, fallback_url):
    """Attempt to fetch a thumbnail URL; fallback if request fails."""
    try:
        response = requests.get(test_url)
        if response.status_code == 200:
            return test_url
    except (requests.exceptions.InvalidSchema, requests.exceptions.MissingSchema):
        pass
    return fallback_url

@register.simple_tag
def find_thumb(source, file_field):
    """Generate a thumbnail URL for the given source and file field."""
    try:
        # Resolve the source and file field
        if isinstance(source, Iterable):
            source = source.first()
        fieldfile = getattr(source, file_field, None)
        if not fieldfile:
            raise ValueError("Fieldfile not found.")

        logger.info(f"Finding thumb: {fieldfile.url}")

        # Handle PDF files
        if 'pdf' in fieldfile.url.lower():
            url = f"?source={fieldfile.name}&env={settings.THUMBNAIL_SERVER_ENV}"
            signed_url = sign_url(url)
            full_thumb_url = f"{settings.THUMBNAIL_SERVER_URL}{signed_url}"
            logger.info(f"Returning PDF thumb: {full_thumb_url}")
            return full_thumb_url

        # Handle other file types
        path_to_jpg = fieldfile.name
        thumbnailer = get_thumbnailer(fieldfile)
        thumbnailer.thumbnail_storage = fieldfile.storage

        size, crop = ("48x48", True) if 'avatars' in path_to_jpg else ("600x600", False)
        test_url = build_thumbnail_url(path_to_jpg, size, settings.THUMBNAIL_SERVER_ENV, crop)
        fallback_url = f"?source={path_to_jpg}&size={size}&env={settings.THUMBNAIL_SERVER_ENV}"

        resolved_url = fetch_thumbnail_url(test_url, fallback_url)
        signed_url = sign_url(resolved_url)
        full_thumb_url = f"{settings.THUMBNAIL_SERVER_URL}{signed_url}"
        logger.info(f"Returning image thumb: {full_thumb_url}")
        return full_thumb_url

    except Exception as e:
        logger.warning(f"FindThumb: exception for {file_field}", exc_info=True)
        return None

@register.simple_tag
def find_preview(source, file_field):
    """Generate a preview URL for the given source and file field."""
    fieldfile = getattr(source, file_field, None)
    if not fieldfile:
        return None

    path, ext = get_file_path(fieldfile)
    if ext.lower() == '.pdf':
        return "https://aviation-static-files.s3.amazonaws.com/img/pdf.svg"
    return fieldfile

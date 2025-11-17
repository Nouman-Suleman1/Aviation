# Reverted to old easy_thumbnails. Many comments. commit 4836f86083dc92afb015ba216d03f1c73342749d


# import logging
# from sorl.thumbnail import get_thumbnail as sorl_get_thumbnail
from easy_thumbnails.files import get_thumbnailer
from rest_framework import fields, serializers

from aviation.apps.attachmentsform.models import Attachment


# logger = logging.getLogger(__name__)


class AttachmentSerializer(serializers.ModelSerializer):
    thumbnail = fields.SerializerMethodField('get_thumbnail')
    url = fields.SerializerMethodField('get_url')
    filename = fields.SerializerMethodField('get_filename')

    class Meta:
        depth = 0
        model = Attachment
        fields = ('id', 'url', 'filename', 'thumbnail')

    # def get_thumbnail(self, obj):
    #     url = None
    #
    #     try:
    #         thumbnail = sorl_get_thumbnail(obj.attachment_file, '150x150', crop='center', quality=99)
    #         url = thumbnail.url
    #     except Exception as e:
    #         logger.warning(
    #             "AttachmentSerializer.get_thumbnail(): exception from sorl_get_thumbnail(). Reason %s" % (e,),
    #             exc_info=True
    #         )
    #
    #     return url

    def get_thumbnail(self, obj):
        thumbnail_size = 150
        try:
            thumbnailer = get_thumbnailer(obj.attachment_file)
            thumbnailer.thumbnail_storage = obj.attachment_file.storage
            thumbnail = thumbnailer.get_thumbnail({'size': (thumbnail_size, thumbnail_size)})
            return thumbnail.url
        except Exception as e:
            return None



    def get_url(self, obj):
        return obj.attachment_file.url

    def get_filename(self, obj):
        return obj.filename

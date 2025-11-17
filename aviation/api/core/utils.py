import base64

from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile

from aviation.apps.account.models import Client, ClientProfile
from aviation.apps.attachmentsform import models as attachment_models


"""
API Core utility classes.
"""
from django.core.paginator import (
    Paginator,
    PageNotAnInteger, EmptyPage
)


class Paginate():
    """
    Convenience class for handling Pagination
    within Django Rest Framework.
    """
    object_count = 0
    paginate_by = 50
    paginate_by_param = 'page_size'
    num_pages = 0

    def paginate_queryset(self, qs, request):
        """
        Responsible for returning correct QS
        based on requested pagination.
        """
        if qs:
            self.object_count = len(qs)
            self.paginate_by = request.QUERY_PARAMS.get(self.paginate_by_param, self.paginate_by)
            paginator = Paginator(qs, self.paginate_by)
            page = request.QUERY_PARAMS.get('page')
            try:
                page = paginator.page(page)
            except PageNotAnInteger:
                # Page not an integer, deliver first page.
                page = paginator.page(1)
            except EmptyPage:
                # Page out of range (e.g. 9999),
                # deliver last page of results
                page = paginator.page(paginator.num_pages)
            self.num_pages = paginator.num_pages
            return page.object_list
        # no results found
        else:
            return []


def files_from_attachments_data(attachments_data):
    """
    Create SimpleUploadedFile instances from base64 encoded data.
    This methods decodes the 'data' value and
    """
    files = []
    for attachment in attachments_data:
        data = base64.b64decode(attachment['data'])
        simple_file = SimpleUploadedFile(
            attachment['filename'], data, content_type='jpeg')
        files.append(simple_file)
    return files


def create_attachments_from_data(attached_to,
                                 attachment_data=None,
                                 uploaded_by=None):
    """
    Create Attachment objects from base64 encoded filedata.

    'attachment_data' is a list of data/filename dictionaries:
    {
        'data': <base_64_encoded_file_data>,
        'filename': 'some_filename.jpg'
    }
    """
    files = []
    if attachment_data:
        files = files_from_attachments_data(attachment_data)
    for file in files:
        attachment_models.Attachment(
            attached_to=attached_to,
            uploaded_by=uploaded_by,
            attachment_file=file,
            date_uploaded=timezone.now()
        ).save()
    return files


def set_client_path(path, client_obj):
    """
    Creates a client.pk-based full path.

    E.g. "/client/27<path>"

    `client_obj` can be a ClientProfile, Client, or client pk (int).
    """
    if isinstance(client_obj, ClientProfile):
        return "/client/{}{}".format(client_obj.client.pk, path)
    elif isinstance(client_obj, Client):
        return "/client/{}{}".format(client_obj.pk, path)
    elif isinstance(client_obj, int):
        return "/client/{}{}".format(client_obj, path)
    else:
        return path

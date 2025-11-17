import base64
import json

from django import http
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.serializers.json import DjangoJSONEncoder

from aviation.api.v1_1.resources.discussions import DiscussionResource
from aviation.apps.account import models as client_models


class JSONAPIResponse(http.HttpResponse):
    """
    An HttpResponse wrapper class.  This is used specifically for
    endpoints that cannot leverage Tastypie's default serialization,
    as the endpoints call off to internal utility methods to generate
    the serialized data.

    In some cases, serialize returns Python object types, such as Decimal
    or DateTime instances.  We need to assure these are transformed
    to valid JSON data types (string, float, dictionary, list, etal).
    """
    def __init__(self, request, data, status=200):
        """
        :param request: The current ``HTTPRequest``. Required so that any
            ``django.contrib.messages`` can be retrieved.
        :param data: A dictionary to be serialized as JSON and returned.
        :returns: An HTTPResponse containing a JSON encoded dictionary with a
            content type of ``application/json``.
        """
        self.request = request
        self.data = data

        response = json.dumps(self.data, cls=DjangoJSONEncoder)

        super(JSONAPIResponse, self).__init__(
            response, content_type='application/json', status=status)


class AddOrEditAPIResource():
    """
    Convenience class for handling collaborators, attachments,
    and discussion; optionally related to a particular object.

    This is shared amongst Expenses, Trips, and other objects in the future
    that have such relationships.
    """
    def __init__(self, request, kwargs, obj=None):
        self.request = request
        self.data = json.loads(request.body.decode())
        self.obj = obj
        self.kwargs = kwargs

    def update_all(self):
        """
        Returns status for each type of update:
        {'status': 'success' or 'error'}
        """
        response = {}
        collaborators_resp = self.update_collaborators()
        attachments_resp = self.update_attachments()
        discussion_resp = self.update_discussion()
        response = {
            'collaborators_updated': collaborators_resp,
            'attachments_updated': attachments_resp,
            'discussion_updated': discussion_resp
        }
        return response

    def update_collaborators(self):
        if 'collaborators' in self.data and self.obj:
            # desired list of collaborators
            desired_collaborator_ids = self.data['collaborators']

            # update collaborators based on desired ids
            try:
                CollaborationResource()\
                    .update_collaborators(desired_collaborator_ids, self.obj)
                return {'status': 'success'}
            except:
                return {'status': 'error'}
        else:
            return {'status': 'unchanged'}

    def update_attachments(self):
        if 'attachments' in self.data:
            attachments = self.data['attachments']
            if len(attachments) > 0:
                files = AttachmentResource()\
                    .files_from_attachments(attachments)

                # update request.FILES accordingly
                FILES = self.request.FILES.copy()
                FILES.setlist('attachments', files)
                self.request.FILES.update(FILES)
                return {'status': 'success'}
            else:
                return {'status': 'unchanged'}
        else:
            return {'status': 'unchanged'}

    def update_discussion(self):
        if 'discussion' in self.data and self.obj:
            discussion = self.data['discussion']
            if 'comment' in discussion:
                # comment text and expense object content type
                text = self.data['discussion']['comment']

                # make internal request to discussions.Add
                response_json = DiscussionResource()\
                    .add_comment_for_object(self.request,
                        self.obj, text, kwargs=self.kwargs)
                return response_json
        else:
            return {'status': 'unchanged'}


class CollaborationResource():
    """
    Used for API interaction with collaboration groups on given
    objects in the system.
    """
    def update_collaborators(self, collaborator_ids, obj):
        """
        Accepts list of ClientProfile IDs and collaboration object.
        Determines which collaborators to add/remove.
        """
        # list of client profiles already collaborating with this obj
        current_collaborator_ids = [collaborator.id for collaborator
            in obj.get_collaborators()]

        # desired list of collaborators
        desired_collaborator_ids = collaborator_ids

        # removed collaborators
        for current_collab_id in current_collaborator_ids:
            if current_collab_id not in desired_collaborator_ids:
                cp = client_models.ClientProfile\
                    .objects.get(id=current_collab_id)
                obj.collaborators.remove(cp)

        # desired collaborators
        for collaborator_id in desired_collaborator_ids:
            cp = client_models.ClientProfile\
                .objects.get(id=collaborator_id)
            obj.add_collaborator(cp)


class AttachmentResource():
    """
    Transform raw base64 encoded image data into
    useable Django files.
    """
    def files_from_attachments(self, raw_attachments):
        files = []
        for attachment in raw_attachments:
            data = base64.b64decode(attachment['data'])
            simple_file = SimpleUploadedFile(attachment['filename'],
                data, content_type='jpeg')
            files.append(simple_file)
        return files

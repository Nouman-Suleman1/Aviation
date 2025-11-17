from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from aviation.api.core import Paginate
from aviation.api.permissions import AwarnysClientPermissions
from aviation.api.v2.api_logging import api_logging
from aviation.apps.account import models as core_models
from ..serializers import people

@api_view(['GET', 'PUT'])
@permission_classes([AwarnysClientPermissions])
@api_logging
def client_profile_view(request, pk=None):
    """
    Handle listing, retrieving, and updating ClientProfile records.
    """
    if request.method == 'GET':
        if pk is None:
            # List view
            queryset = core_models.ClientProfile.objects.filter(
                client=request.awarnys_client,
                active=True
            )
            paginated_queryset = Paginate.paginate_queryset(queryset, request)
            serializer = people.ClientProfileSerializer(paginated_queryset, many=True)
            return Paginate.get_paginated_response(serializer.data)
        else:
            # Retrieve view
            try:
                client_profile = core_models.ClientProfile.objects.get(
                    pk=pk,
                    client=request.awarnys_client,
                    active=True
                )
            except core_models.ClientProfile.DoesNotExist:
                return Response(status=status.HTTP_404_NOT_FOUND)
            serializer = people.ClientProfileSerializer(client_profile)
            return Response(serializer.data)

    elif request.method == 'PUT' and pk is not None:
        # Update view
        try:
            client_profile = core_models.ClientProfile.objects.get(
                pk=pk,
                client=request.awarnys_client,
                active=True
            )
        except core_models.ClientProfile.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

        serializer = people.ClientProfileSerializer(client_profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)

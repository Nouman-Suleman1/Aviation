
from rest_framework.permissions import BasePermission
from aviation.apps.account import models as account_models


class AwarnysClientPermissions(BasePermission):
    """
    Used to check permissions for DRF-based client endpoints.
    """

    def has_permission(self, request, view):
        """
        Check whether profile has required client-level permission.
        Returns True if view has no `client_permission` property.
        """
        logged_in = request.user and request.user.is_authenticated

        if not logged_in:
            return False

        if not request.user:
            return False

        perm = getattr(view, 'client_permission', None)

        if perm:
            # does the user have these global permissions
            if perm in request.user_profile.permissions_set:
                return True
            else:
                return False

        return True

    def has_object_permission(self, request, view, obj):
        """
        Check whether profile has required object-level permission.
        Returns True if view has no `object_permission` property.
        """
        perm = getattr(view, 'object_permission', None)

        if perm:
            return request.user.has_perm(perm, obj)

        return True


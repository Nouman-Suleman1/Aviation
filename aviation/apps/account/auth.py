from aviation.apps.account import utils


class ClientPermsBackend(object):
    """
    Used to check Client object permissions.

    """
    supports_anonymous_user = True
    supports_object_permissions = True
    supports_inactive_user = True

    def authenticate(self):
        """
        Always returns None since this backend does not provide any
        authentication.

        """
        return None

    def get_user(self, user_id):
        """
        Always returns None since this backend does not provide direct access
        to users.

        """
        return None

    def has_perm(self, user, perm, obj=None):
        """
        Checks if the user has permission to a Client-related object.

        """
        if not user.is_active:
            return False
        return utils.has_permission(user, obj, perm)

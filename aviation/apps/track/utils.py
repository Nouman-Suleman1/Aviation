

class TrackedObjectInfoMixin(object):

    def can_delete(self):
        """
        Returns ``True`` if this object has an ID.
        """
        return bool(self.obj.id)

    def can_view(self, profile):
        """
        Returns ``True`` if this object has an ID.
        By default this grants "view" permissions for detail pages
        on Aircraft, Legs and trips. If you wish to be more restrictive
        in detail pages a user can view, do it in a subclass.
        """
        return bool(self.obj.id)

    def can_edit(self, profile):
        """
        This mixin method always returns False.
        Override this method in a subclass for object-type-specific perm logic.
        """
        return False

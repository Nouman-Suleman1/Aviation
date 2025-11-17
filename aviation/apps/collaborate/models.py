"""
No concrete models are created by the collaborate app.
"""
from django.contrib.contenttypes.models import ContentType
from django.db import models
from aviation.apps.account import models as core_models
from django.urls import reverse


class Collaboration(models.Model):
    """
    An abstract base model for collaboration.

    Terms:

    collaborate_owner
        The profile who is ultimately responsibile for the object.
        NOTE: Sometimes ``collaborate_owner`` may not have a value.

    assigned
        The profile currently with edit / review control of the object.
        NOTE: Sometimes ``assigned`` may not have a value.

    collaborators
        A queryset of profiles who are collaborating on this object.
    """
    collaborate_owner = models.ForeignKey('account.ClientProfile', null=True,
                                          blank=True, related_name='%(app_label)s_%(class)s_owned', on_delete=models.PROTECT)

    assigned = models.ForeignKey('account.ClientProfile', null=True,
                                 blank=True, related_name='%(app_label)s_%(class)s_assigned', on_delete=models.PROTECT)
    assigned_deadline = models.DateField(null=True, blank=True)

    collaborators = models.ManyToManyField('account.ClientProfile',
                                           related_name='%(app_label)s_%(class)s_shared')

    class Meta:
        app_label = 'collaborate'
        abstract = True

    def get_collaborators(self):
        """
        Get the collaborators queryset, caching the response for future calls
        to ``get_collaborators``.
        """
        if not hasattr(self, '_collaborators'):
            group = self.get_invited_collaborators()
            extra = self.get_extra_collaborators()
            all = group | extra
            self._collaborators = all.distinct() \
                .select_related('user', 'user__identity') \
                .order_by('first_name', 'last_name')

        return self._collaborators

    def get_extra_collaborators(self):
        """
        Returns a queryset of ClientProfiles which cannot be removed from
        this object's collaboration group. This includes the "owner" and
        "assigned".

        If you override this method be sure to OR the return value
        from super() with your own queryset of extra ClientProfiles, i.e.:

           return my_extra_profiles | super(<model>, self)\
                                         .get_extra_collaborators()

        """
        extra_pks = []
        if self.assigned_id:
            extra_pks.append(self.assigned_id)
        if self.collaborate_owner_id:
            extra_pks.append(self.collaborate_owner_id)
        extra = core_models.ClientProfile.objects.filter(pk__in=extra_pks)
        return extra

    def get_invited_collaborators(self):
        """
        Return the invited collaborators queryset, caching the response for
        future calls to ``get_invited_collaborators``.
        """
        if not hasattr(self, '_invited_collaborators'):
            self._invited_collaborators = (
                self.collaborators.order_by('first_name', 'last_name')
                    .select_related('user', 'user__identity')
            )
        return self._invited_collaborators

    def is_collaborator(self, profile):
        """
        Returns ``True`` if the profile is a collaborator on this object.
        """
        if profile in getattr(self, '_collaborators', {}):
            return True
        if profile.pk and profile.pk in (
                self.assigned_id, self.collaborate_owner_id):
            # Don't force getting collaborators if they're an extra
            # collaborator - saves some queries.
            return True
        return profile in list(self.get_collaborators())

    def add_collaborator(self, profile):
        """
        Adds `profile` to the group of invited collaborators
        if `profile` is not already a collaborator, resetting
        local caches as necessary.
        """
        if not self.is_collaborator(profile):
            self.collaborators.add(profile)
            # reset the cache(s) because the collab group has changed
            delattr(self, '_invited_collaborators')
            if hasattr(self, '_collaborators'):
                delattr(self, '_collaborators')
            if hasattr(self, '_non_collaborators'):
                delattr(self, '_non_collaborators')

    def remove_collaborator(self, profile):
        """
        Removes `profile` from the group of invited collaborators,
        resetting local caches as necessary.
        """
        if profile in self.get_invited_collaborators():
            self.collaborators.remove(profile)
            # reset the cache(s) because the collab group has changed
            delattr(self, '_invited_collaborators')
            if hasattr(self, '_collaborators'):
                delattr(self, '_collaborators')
            if hasattr(self, '_non_collaborators'):
                delattr(self, '_non_collaborators')

    def grant_permissions(self, profile):
        """
        Returns a list of permissions which are granted due to collaboration.
        """
        assert isinstance(profile, core_models.ClientProfile)

        super_obj = super(Collaboration, self)
        if hasattr(super_obj, 'grant_permissions'):
            perms = super_obj.grant_permissions(profile)
        else:
            perms = []

        if self.is_collaborator(profile):
            # In general, collaborators can view and edit any object.
            if 'view' not in perms:
                perms.append('view')
            if 'edit' not in perms:
                perms.append('edit')
        return perms

    def revoke_permissions(self, profile):
        """
        Returns a list of permissions which are revoked due to collaboration.
        """
        assert isinstance(profile, core_models.ClientProfile)

        super_obj = super(Collaboration, self)
        if hasattr(super_obj, 'revoke_permissions'):
            perms = super_obj.revoke_permissions(profile)
        else:
            perms = []
        return perms

    def get_group_edit_url(self):
        """
        Returns the url used to edit a collaboration group
        """
        ctype = ContentType.objects.get_for_model(self)
        return reverse('collaboration-group-edit', kwargs={'ctype': ctype.pk, 'pk': self.pk})

from django.db.models import Manager, Q

from aviation.apps.account.models import ClientProfile


class ServiceAccountManager(Manager):

    def for_profile(self, profile):
        """
        Returns list of service accounts for a given client profile
        with admin permissions.
        """
        # assure client has admin permissions
        if 'edit' in profile.permissions:
            # ServiceAccounts associated with any user in the Client.
            q_args = Q(profile__client=profile.client, account__isnull=False, active=True)
        else:
            # ServiceAccounts associated with current user.
            q_args = Q(profile=profile, account__isnull=False, active=True)

        # return only ServiceAccounts whos profiles are related
        # and have an associated Awarnys Account
        return self.filter(q_args)

from django.contrib.auth import models as auth_models
from django.contrib.auth.models import User;
# from django.contrib.auth.management import create_superuser
from django.db.models.signals import post_syncdb, post_save

from easy_thumbnails.signals import saved_file
from easy_thumbnails.signal_handlers import generate_aliases

from aviation.apps.identities import models


def initial_setup(sender, created_models, **kwargs):
    users = auth_models.User.objects.all()
    for user in users:
        models.Identity.objects.get_or_create(user=user)
    if not users:
        created_models_plus_user = list(created_models)
        if auth_models.User not in created_models:
            created_models_plus_user.append(auth_models.User)
        # Call create_superuser now the Identity table has been created.
        #User.objects.create_superuser(
        #    sender=sender, created_models=created_models_plus_user, **kwargs)


def create_identity(instance, created, **kwargs):
    if created:
        # Create an identity for newly created users.
        models.Identity.objects.get_or_create(user=instance)


# Disconnect the create superuser auth signal, we'll do it after creating
# identities.
post_syncdb.disconnect(
    sender=auth_models,
    dispatch_uid="django.contrib.auth.management.create_superuser")
post_syncdb.connect(initial_setup, sender=models)
post_save.connect(create_identity, sender=models.User)


# Generate thumbnail aliases whenever a file is saved.
saved_file.connect(generate_aliases)

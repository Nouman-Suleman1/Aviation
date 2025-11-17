

def check_is_collaborator(objects, profile):
    """
    Attach whether a profile is a collaborator of a list of model instances in
    an efficient manner.

    Calls to ``obj.is_collaborator(profile)`` will cause no additional
    queries.
    """
    object_map = {}
    for obj in objects:
        object_map.setdefault(type(obj), []).append(obj)

    for model_class, class_objs in object_map.items():
        related_name = (
            model_class._meta.get_field('collaborators')
            .remote_field.related_name
        )

        # Get a list of all the objects
        matches = getattr(profile, related_name).values_list('pk', flat=True)

        for obj in class_objs:
            profiles = getattr(obj, 'collaborating_profiles', {})
            found = (
                (profile.pk and profile.pk in (
                    obj.assigned_id, obj.collaborate_owner_id))
                or obj.pk in matches
            )
            profiles[profile] = found
            obj.collaborating_profiles = profiles

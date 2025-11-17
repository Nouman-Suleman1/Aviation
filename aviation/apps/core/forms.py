

class SetDeleteFieldMixin(object):
    """
    Handles form "delete" field for object instance.
    """

    def set_delete_field(self, help_text=None):
        """
        If the object can be deleted add help text.
        Otherwise remove the delete field.
        """
        if hasattr(self.instance, 'can_delete'):
            if not self.instance.can_delete:
                del self.fields['delete']
            else:
                field = self.fields['delete']
                field.required = False
                if help_text:
                    field.help_text = help_text
        else:
            del self.fields['delete']

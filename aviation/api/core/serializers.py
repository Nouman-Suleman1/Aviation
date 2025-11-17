from rest_framework import serializers


class BaseModelSerializer(serializers.ModelSerializer):
    """
    Convenience class for sharing methods and properties across
    all ModelSerializers in the system.

    Allows for manually passing desired 'fields' as kwargs argument.
    """
    def __init__(self, instance=None, data=None, depth=0, **kwargs):
        # Don't pass the 'fields' arg up to the superclass
        fields = kwargs.pop('fields', None)
        exclude = kwargs.pop('exclude', None)

        super(BaseModelSerializer, self)\
            .__init__(instance=instance, data=data, **kwargs)

        if fields:
            # Drop any fields that are not specified in the `fields` argument.
            allowed = set(fields)
            existing = set(self.fields.keys())
            for field_name in existing - allowed:
                self.fields.pop(field_name)

        if exclude:
            removed = set(exclude)
            for field_name in removed:
                # continue even if `field_name` does not exist in self.fields
                self.fields.pop(field_name, None)

    @property
    def get_errors(self):
        """
        NOTE: This works for the one case of InvoiceSerializer.
        We will need to investigate further how we can make
        this error handling more robust when multiple form
        validation errors occur, etc.
        examples:
            1. {transaction: [{'created_by': [u'This field is required.'],
                 'expensed_by': [u'This field is required.']}]}

            2. {'client': [u'This field is required.']}
        """
        if isinstance(self.errors, list):
            return self.errors

        errors = {}
        if self.errors.get('__all__'):
            errors['status'] = 'error'
            errors['errors'] = self.errors["__all__"][0]
        else:
            for err_key, err_val in list(self.errors.items()):
                # multiple errors present (possibly nested)
                if len(err_val) > 0:
                    # this could be one unicode field
                    # or it could be a list of fields.
                    # Gotta <3 Django form errors!
                    err = err_val[0]
                    if type(err) is str:
                        errors[err_key] = err
                    elif type(err_val[0]) is dict and 'non_field_errors' in err_val[0].keys():
                        errors[err_key] = err.get('non_field_errors')[0]
                    else:
                        # list of fields
                        err_list = []
                        # since Django forms wraps each value in a list,
                        # we'd like to strip it out and make it nice
                        # for the response JSON.
                        # for key, val in list(err.items()):
                        #     err_list.append({key: val[0]})
                        errors[err_key] = err_list
                else:
                    # only one error present
                    errors[err_key] = [err_val[0]]
        return errors

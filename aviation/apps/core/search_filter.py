from django.db.models import Q


class DateFilterMixin(object):
    """
    Base mixin class for search and filter views.
    """

    def filter_dates(self, queryset, **kwargs):
        """
        Filter the queryset depending on the start and end date values.

        To filter on a single field, just use the ``field_name`` parameter.
        Alternatively, if there are both start and end date fields, use
        ``field_name`` for the start date field and ``end_field_name`` for the
        end date field.
        """
        q = self.filter_dates_q(**kwargs)
        if not q:
            return queryset
        return queryset.filter(q)

    def filter_dates_q(self, start, end, field_name, end_field_name=None):
        """
        Build a Q object based on the start and end date values.
        """
        filter_data = {}
        if end_field_name:
            # `field_name` and `end_field_name` fields specify
            # a date range in a model.
            #
            # Match if any date on or between `field_name` and
            # `end_field_name` lies within the filter range
            # `start` to `end`.
            #
            # In the following diagram each numbered line indicates
            # a particular scenario of instance date field values.
            # The first four instance field values fall within the
            # desired `start` to `end` range and should match.
            #
            #               `start`           `end`
            #                  |                |
            #  1.       A------B                |
            #                  |                |
            #  2.              |             C------D
            #                  |                |
            #  3.         E--------------------------F
            #                  |                |
            #  4.              |   G--------H   |
            #                  |                |
            #
            # Ranges 5 and 6 have no portion of their dates within
            # the `start` - `end` range and will not match.
            #
            #               `start`           `end`
            #                  |                |
            #  5.   I------J   |                |
            #                  |                |
            #  6.              |                |   K------L
            #
            if start:
                filter_data['{0}__gte'.format(end_field_name)] = start
            if end:
                filter_data['{0}__lte'.format(field_name)] = end
        else:
            # `field_name` field specifies a specific date for a model.
            if start:
                if end:
                    filter_data['{0}__range'.format(field_name)] = (start, end)
                else:
                    filter_data['{0}__gte'.format(field_name)] = start
            elif end:
                filter_data['{0}__lte'.format(field_name)] = end
        return Q(**filter_data)

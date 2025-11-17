from django.db.models.aggregates import Aggregate, Sum
from django.db.models import aggregates as sql_aggregates

class SumBool(Aggregate):
    """
    An aggregate to Sum the true values in a boolean field.

    Pass ``negate=True`` to count ``False`` values instead.
    """
    name = 'Sum'

    def add_to_query(self, query, alias, col, source, is_summary):
        """
        Add the SQL for summing the boolean field.
        """
        aggregate = SumBoolSql(col, source=source, is_summary=is_summary,
            **self.extra)
        query.aggregates[alias] = aggregate


class SumBoolSql(sql_aggregates.Sum):
    """
    A postgres-specific SQL aggregate that casts boolean fields to integers so
    they can be summed.
    """
    is_ordinal = True
    sql_template = '%(function)s(CAST(%(negate)s%(field)s as int))'

    def __init__(self, col, negate=False, **extra):
        negate = negate and 'NOT ' or ''
        super(SumBoolSql, self).__init__(col, negate=negate, **extra)


def distinct_sum(qs, field_name):
    """
    Calculate the sum of a field for a distinct queryset.

    Aggregation doesn't treat rows as distinct so the sum total is larger than
    it should be. To get around this problem, build a basic queryset of items
    that uses the original qs as a subquery, then aggregate against that.

    Not as efficient, but still better than iterating thousands of records.
    """
    total_qs = qs.model.objects.filter(pk__in=qs)
    return total_qs.aggregate(total=Sum(field_name))['total'] or 0

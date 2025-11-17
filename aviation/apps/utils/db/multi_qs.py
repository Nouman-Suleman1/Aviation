import itertools


class SimpleMultiQuerySet(object):
    """
    A QuerySet-like object that allows multiple querysets to be chained.
    """
    def __init__(self, querysets, *args, **kwargs):
        self.querysets = querysets

    def count(self, iterate=False):
        if not hasattr(self, '_count'):
            if iterate:
                count = lambda qs: len(qs)
            else:
                count = lambda qs: qs.count()
            self._count = sum([count(qs) for qs in self.querysets])
        return self._count

    def __len__(self):
        return self.count(iterate=True)

    def __contains__(self, obj):
        for qs in self.querysets:
            if obj in qs:
                return True
        return False

    def __iter__(self):
        return self.iterator()

    def filter(self, *args, **kwargs):
        self.querysets = [queryset.filter for queryset in self.querysets]

    def iterator(self, limit=None):
        for counter, row in enumerate(itertools.chain(*self.querysets)):
            if limit and counter >= limit:
                return
            yield row

    def __getitem__(self, item):
        if not isinstance(item, slice):
            if item < 0:
                raise ValueError('negative slicing not allowed')
            seen = 0
            for qs in self.querysets:
                count = qs.count()
                if item - seen < count:
                    return qs[item - seen]
                seen += count
            raise IndexError('list index out of range')
        limit = item.stop
        if limit is not None:
            if item.start:
                limit += item.start
            if item.step:
                limit *= item.step
        this = self.iterator(limit)
        return list(itertools.islice(this, item.start, item.stop, item.step))


class MultiQuerySet(SimpleMultiQuerySet):
    """
    A QuerySet-like object allowing multiple querysets to be combined,
    correctly ordering the output across all the querysets.
    """

    def __init__(self, querysets, order_by=(), *args, **kwargs):
        super(MultiQuerySet, self).__init__(
            querysets=querysets, order_by=order_by, *args, **kwargs)
        self.orig_order_fields = order_by
        self.order_fields = order_by

    def get_order_fields(self):
        return self._order_fields

    def set_order_fields(self, value):
        self._order_fields = order_fields = []
        for field_name in value:
            desc = field_name.startswith('-')
            if desc:
                field_name = field_name[1:]
            order_fields.append((field_name, desc))

    order_fields = property(get_order_fields, set_order_fields)

    def iterator(self, limit=None):
        values = []
        for qs in self.querysets:
            if limit:
                iter_qs = iter(qs.order_by(*self.orig_order_fields)[:limit])
            else:
                iter_qs = qs.order_by(*self.orig_order_fields).iterator()
            try:
                values.append((iter_qs.__next__(), iter_qs))
            except StopIteration:
                pass
        while values:
            next = 0
            value = values[0][0]
            for i in range(1, len(values)):
                cmp_value = values[i][0]
                for field_name, desc in self.order_fields:
                    cmp_v = getattr(cmp_value, field_name, None)
                    v = getattr(value, field_name, None)
                    if cmp_v != v:
                        # Can't compare None to some datatypes. Consider it
                        # always lower.
                        if v is None:
                            lower = False
                        elif cmp_v is None:
                            lower = True
                        else:
                            lower = cmp_v < v
                        if lower ^ desc:
                            next = i
                            value = cmp_value
                        break
            yield value
            qs = values.pop(next)[1]
            try:
                values.append((qs.__next__(), qs))
            except StopIteration:
                pass

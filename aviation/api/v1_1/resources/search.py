import re

from django.db.models import Q

from tastypie.resources import Resource


class SearchResource(Resource):
    """
    A convenience resource for simplifying complex search queries.
    This class can be used for searching of filtering model objects.
    """
    def normalize_query(self, query_string,
                        findterms=re.compile(r'"([^"]+)"|(\S+)').findall,
                        normspace=re.compile(r'\s{2,}').sub):
        """
        Splits the query string into keywords, removing spaces
        and grouping quoted words together.

        Example:
            >>> normalize_query('  some random  words "with   quotes  "')
            ['some', 'random', 'words', 'with quotes']
        """
        return [normspace(' ', (t[0] or t[1]).strip())
                for t in findterms(query_string)]

    def get_query(self, query_string, search_fields):
        """
        Returns a query of Q objects. This combo searches keywords
        within a model by testing the given search fields.
        """
        query = None  # query to search for every search term

        terms = self.normalize_query(query_string)
        for term in terms:
            or_query = None  # query to search for a given term in each field
            for field_name in search_fields:
                q = Q(**{"%s__icontains" % field_name: term})
                if or_query is None:
                    or_query = q
                else:
                    or_query = or_query | q
            if query is None:
                query = or_query
            else:
                query = query & or_query
        return query

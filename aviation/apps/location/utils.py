

def process_location_value(loc):

    value = ''

    # special Location "In Flight"
    if loc.main_code == 'INFLIGHT':
        return loc.name

    if loc.municipality is None:
        # it's a top-level like 'Crested Butte, CO'

        if loc.region.local_code and \
           loc.region.country.name == 'United States':

            value = '{}, {}'.format(loc.name, loc.region.local_code)
        else:
            value = '{}, {}, {}'.format(
                loc.name, loc.region.name, loc.region.country.name)
    else:  # we're dealing with an airport, or similar

        if loc.municipality.region.country.name == 'United States':

            if loc.municipality.region.local_code:
                value = '{}, {}'.format(
                    loc.municipality.name,
                    loc.municipality.region.local_code)
            else:
                value = '{}, {}'\
                    .format(loc.municipality.name, loc.region.name)
        else:
            if loc.municipality.name:
                value = '{}, {}, {}'.format(
                    loc.municipality.name,
                    loc.region.name,
                    loc.region.country.name)
            else:
                value = '{}, {}'.format(
                    loc.region.name,
                    loc.region.country.name)

        # add in the airport name and code
        value = '{} - {} ({})'.format(
            value,
            loc.name,
            loc.main_code
        )

    return value

def process_matches(matches, output):
    """
    if there is an exact match or a partial match with an airport code,
    format a list item and remove it from output list, then put first
    
    expect:
        `matches`: the filtered queryset of partial_match or exact_match
        'output': the complete list of filtered results
    """
    
    make_suggest_item = lambda x: {
        'value': x.id,
        'label': process_location_value(x)}    
    
    if matches:
        for item in reversed(matches):
            match_item = make_suggest_item(item)
            if match_item in output:
                output.remove(match_item)
            output.insert(0, match_item)
    
    return output

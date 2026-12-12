
def habitat_fixer(habitats):
    """Fixes IUCN Red List elevations

    A standard fixer for IUCN Red List elevations.
    
    fills default values for season ('Seasonal Occurrence Unknown'),
    suitability ('Unknown') and majorimportance ('No').
    """

    def capitalize_complex_string(s):
        '''Necessary because IUCN Red List does not honour string cases'''

        # Split the string by spaces
        words = s.split(' ')
        capitalized_words = []

        for word in words:
            # Split each word by hyphens
            sub_words = word.split('-')
            capitalized_sub_words = [sub_word.capitalize() for sub_word in sub_words]
            capitalized_word = '-'.join(capitalized_sub_words)
            capitalized_words.append(capitalized_word)

        # Join the capitalized words by spaces
        return ' '.join(capitalized_words)

    for h in habitats:
        if h['season'] is None:
            h['season'] = 'Seasonal Occurrence Unknown'
        else:
            h['season'] = capitalize_complex_string(h['season'])

        if h['suitability'] is None:
            h['suitability'] = 'Unknown'
        else:
            h['suitability'] = capitalize_complex_string(h['suitability'])

        if h['majorImportance'] is None:
            h['majorImportance'] = 'No'
        else:
            h['majorImportance'] = capitalize_complex_string(h['majorImportance'])

    return habitats
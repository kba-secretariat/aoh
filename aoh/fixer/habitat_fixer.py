
def habitat_fixer(habitats):
    """Fixes IUCN Red List elevations

    A standard fixer for IUCN Red List elevations.
    
    fills default values for season ('Seasonal Occurrence Unknown'),
    suitability ('Unknown') and majorimportance ('No').
    """
        
    for h in habitats:
        h['season'] = h.get('season', 'Seasonal Occurrence Unknown')
        h['suitability'] = h.get('suitability', 'Unknown')
        h['majorimportance'] = h.get('majorimportance', 'No')
    
    return habitats
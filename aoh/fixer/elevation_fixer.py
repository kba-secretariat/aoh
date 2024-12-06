
def elevation_fixer(elevation_lower, elevation_upper, default_lower=-500, default_upper=9000, min_range=50):
    """Fixes IUCN Red List elevations

    A standard fixer for IUCN Red List elevations.

    default_lower is -500
    default_upper is 9000

    If elevation values are are inverted, its impossible to know which
    one is wrong.
        Inserts default values for both:
            elevation_lower -> default_lower
            elevation_upper -> default_upper
    Sometimes one or both elevations are missing.
        Inserts default values for the missing one(s):
            elevation_lower -> default_lower
            elevation_upper -> default_upper
    Sometimes elevaions may be unreasonable.
    E.g. below -500 or above 9000 (It's over 9000!)
        Inserts default values for the unreasonable one(s):
            elevation_lower -> default_lower
            elevation_upper -> default_upper
    
    Sometimes the interval is too small to be useful for practical
    purposes.
    E.g. elevation range below 50m.
        Expand the elevation range to the min_range, adding half of what's
        missing below the lower elevation, and the other half above the upper
        elevation. THEN, if the lower or upper elevations are out of bounds
        (outside of the default_lower to default_upper range), shift both ranges
        up or down accordingly.
    """

    # Warning, the order of the fixes is important!!!

    # When elevation values are inverted it's impossible to know which is wrong.
    # So set both to defaults.
    if elevation_lower is not None and elevation_upper is not None:
        if elevation_lower > elevation_upper:
            elevation_lower = default_lower
            elevation_upper = default_upper

    # Sometimes elevation values are missing.
    # So set that one to default.
    if elevation_lower is None:
        elevation_lower = default_lower
    if elevation_upper is None:
        elevation_upper = default_upper

    # Sometimes the elevations may simply be unreasonable
    if elevation_lower < default_lower:
        elevation_lower = default_lower
    if elevation_upper > default_upper:
        elevation_upper = default_upper

    # If the elevation extent is too small, it makes no sense to make a model.
    if elevation_upper - elevation_lower < min_range:
        # Find the difference to have at least 50m elevation range
        diff = min_range - (elevation_upper - elevation_lower)
        # Distribute it up and down
        elevation_lower = elevation_lower - (diff // 2)  # minus floor division
        elevation_upper = elevation_upper + -(-diff // 2) # plus ceiling division hack
        # Oh no! Now you may have elevations out of bounds! Fix it.
        # Either by moving everything up
        if elevation_lower < default_lower:
            diff = default_lower - elevation_lower
            elevation_lower = elevation_lower + diff
            elevation_upper = elevation_upper + diff
        # Or down
        if elevation_upper > default_upper:
            diff = elevation_upper - default_upper
            elevation_lower = elevation_lower - diff
            elevation_upper = elevation_upper - diff
    
    return (elevation_lower, elevation_upper)
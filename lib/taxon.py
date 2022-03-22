import iucn_modlib
import psycopg2


def TaxonFactoryIUCN(
        sp, token,
        fixElevation = True,
        fixSuitabilities = True,
        fixUnmappable = 'esa_cci'):
    tax = iucn_modlib.TaxonFactory(sp, token)
    # fix taxon object
    if fixElevation:
        tax.fix('elevation')
    if fixSuitabilities:
        tax.fix('suitabilities')
    if fixUnmappable is not None:
        tax.fix('unmappable', unmapList=fixUnmappable)
    return tax

def TaxonFactoryKBA(
    id, con,
    fixElevation = True,
    fixSuitabilities = True,
    fixUnmappable = 'esa_cci'):
    # try typecastint to int
    try:
        id = int(id)
    except:
        raise ValueError('id must be int or int-castable')
    # collate species record
    with con.cursor(cursor_factory = psycopg2.extras.RealDictCursor) as cur:
        cur.execute(f'SELECT * from iucn_species where taxonid = {id}')
        assessment = cur.fetchall()
        cur.execute(f'SELECT * from iucn_habitats where taxonid = {id}')
        habitats = cur.fetchall()
    # create taxon object
    tax = iucn_modlib.Taxon(
        taxonid            = assessment[0]['taxonid'],
        scientific_name    = assessment[0]['scientific_name'],
        kingdom            = assessment[0]['kingdom'],
        phylum             = assessment[0]['phylum'],
        class_             = assessment[0]['class'],
        order              = assessment[0]['order'],
        family             = assessment[0]['family'],
        genus              = assessment[0]['genus'],
        main_common_name   = assessment[0]['main_common_name'],
        authority          = assessment[0]['authority'],
        published_year     = assessment[0]['published_year'],
        assessment_date    = assessment[0]['assessment_date'],
        category           = assessment[0]['category'],
        criteria           = assessment[0]['criteria'],
        population_trend   = assessment[0]['population_trend'],
        marine_system      = assessment[0]['marine_system'],
        freshwater_system  = assessment[0]['freshwater_system'],
        terrestrial_system = assessment[0]['terrestrial_system'],
        assessor           = assessment[0]['assessor'],
        reviewer           = assessment[0]['reviewer'],
        aoo_km2            = assessment[0]['aoo_km2'],
        eoo_km2            = assessment[0]['eoo_km2'],
        elevation_upper    = assessment[0]['elevation_upper'],
        elevation_lower    = assessment[0]['elevation_lower'],
        depth_upper        = assessment[0]['depth_upper'],
        depth_lower        = assessment[0]['depth_lower'],
        errata_flag        = assessment[0]['errata_flag'],
        errata_reason      = assessment[0]['errata_reason'],
        amended_flag       = assessment[0]['amended_flag'],
        amended_reason     = assessment[0]['amended_reason'],
        habitats           = [dict(h) for h in habitats]
    )
    # fix taxon object
    if fixElevation:
        tax.fix('elevation')
    if fixSuitabilities:
        tax.fix('suitabilities')
    if fixUnmappable is not None:
        tax.fix('unmappable', unmapList=fixUnmappable)
    #return
    return tax

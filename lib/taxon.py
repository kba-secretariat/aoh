import iucn_modlib
import pandas
import numpy
import os
try:
    import psycopg2
    import psycopg2.extras
except:
    print('psycopg2 not found. Some functionalities may not be available.')


def TaxonFactoryRedListAPI(
        species, token,
        fixElevation = True,
        fixSuitabilities = True,
        fixUnmappable = 'esa_cci'):
    tax = iucn_modlib.TaxonFactory(species, token)
    # fix taxon object
    if fixElevation:
        tax.fix('elevation')
    if fixSuitabilities:
        tax.fix('suitabilities')
    if fixUnmappable is not None:
        tax.fix('unmappable', unmapList=fixUnmappable)
    return tax


def loadBatchSource(path):
    # load assessment table
    assessments = pandas.read_csv(os.path.join(path,'assessments.csv'), low_memory = False)
    # load taxonomy table
    taxonomy = pandas.read_csv(os.path.join(path,'taxonomy.csv'), low_memory = False)
    # fix habitat table and fix
    habitats = pandas.read_csv(os.path.join(path,'habitats.csv'), low_memory = False)
    habitats.loc[habitats.season == 'passage', 'season'] = 'Passage'
    habitats.loc[habitats.season == 'resident', 'season'] = 'Resident'
    habitats.loc[habitats.season == 'breeding', 'season'] = 'Breeding Season'
    habitats.loc[habitats.season == 'non-breeding', 'season'] = 'Non-Breeding Season'
    habitats.loc[habitats.season == 'unknown', 'season'] = 'Seasonal Occurrence Unknown'
    habitats.rename(columns={
        'assessmentId': 'assid',
        'internalTaxonId': 'taxonid',
        'scientificName': 'scientific_name',
        'code': 'code',
        'name': 'habitat',
        'majorImportance': 'majorimportance',
        'season': 'season',
        'suitability': 'suitability'},
        inplace=True)
    # load all_other_fields table
    all_other_fields = pandas.read_csv(os.path.join(path,'all_other_fields.csv'), low_memory = False)
    # load common_names table
    common_names = pandas.read_csv(os.path.join(path,'common_names.csv'), low_memory = False)
    # Return
    return {
        'assessments': assessments,
        'taxonomy': taxonomy,
        'habitats': habitats,
        'all_other_fields': all_other_fields,
        'common_names': common_names
        }


def TaxonFactoryRedListBatch(
    species, source,
    fixElevation = True,
    fixSuitabilities = True,
    fixUnmappable = 'esa_cci'):
    # determine source type
    if type(source) != dict:
        source = loadBatchSource(source)
    # defind ids
    try:
        taxid = int(species)
    except:
        taxid = source['assessments'].loc[source['assessments'].scientificName == species, 'internalTaxonId'].values[0]
    # filter tables
    assessments = source['assessments'].loc[source['assessments'].internalTaxonId == taxid]
    taxonomy = source['taxonomy'].loc[source['taxonomy'].internalTaxonId == taxid]
    habitats = source['habitats'].loc[source['habitats'].taxonid == taxid]
    all_other_fields = source['all_other_fields'].loc[source['all_other_fields'].internalTaxonId == taxid]
    common_names = source['common_names'].loc[source['common_names'].internalTaxonId == taxid].loc[source['common_names'].main == True]
    # create taxon object
    tax = iucn_modlib.Taxon(
        taxonid            = assessments['internalTaxonId'].values[0],
        scientific_name    = assessments['scientificName'].values[0],
        kingdom            = taxonomy['kingdomName'].values[0],
        phylum             = taxonomy['phylumName'].values[0],
        class_             = taxonomy['className'].values[0],
        order              = taxonomy['orderName'].values[0],
        family             = taxonomy['familyName'].values[0],
        genus              = taxonomy['genusName'].values[0],
        main_common_name   = common_names['name'].values[0],
        authority          = taxonomy['authority'].values[0],
        published_year     = assessments['yearPublished'].values[0],
        assessment_date    = assessments['assessmentDate'].values[0],
        category           = assessments['redlistCategory'].values[0],
        criteria           = assessments['redlistCriteria'].values[0],
        population_trend   = assessments['populationTrend'].values[0],
        marine_system      = assessments['systems'].values[0].find('Marine') != -1,
        freshwater_system  = assessments['systems'].values[0].find('Freshwater') != -1,
        terrestrial_system = assessments['systems'].values[0].find('Terrestrial') != -1,
        #assessor           = X[''].values[0],
        #reviewer           = X[''].values[0],
        assessor           = 'AOH modeller: not available in batch',
        reviewer           = 'AOH modeller: not available in batch',
        aoo_km2            = all_other_fields['AOO.range'].values[0],
        eoo_km2            = all_other_fields['EOO.range'].values[0],
        elevation_upper    = int(all_other_fields['ElevationUpper.limit'].values[0]) \
            if not numpy.isnan(all_other_fields['ElevationUpper.limit'].values[0]) else None,
        elevation_lower    = int(all_other_fields['ElevationLower.limit'].values[0]) \
            if not numpy.isnan(all_other_fields['ElevationLower.limit'].values[0]) else None,
        depth_upper        = int(all_other_fields['DepthUpper.limit'].values[0]) \
            if not numpy.isnan(all_other_fields['DepthUpper.limit'].values[0]) else None,
        depth_lower        = int(all_other_fields['DepthLower.limit'].values[0]) \
            if not numpy.isnan(all_other_fields['DepthLower.limit'].values[0]) else None,
        #errata_flag        = X[''].values[0],
        #errata_reason      = X[''].values[0],
        #amended_flag       = X[''].values[0],
        #amended_reason     = X[''].values[0],
        errata_flag        = 'AOH modeller: not available in batch',
        errata_reason      = 'AOH modeller: not available in batch',
        amended_flag       = 'AOH modeller: not available in batch',
        amended_reason     = 'AOH modeller: not available in batch',
        habitats           = habitats.to_dict('records')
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


def TaxonFactoryKBA(
    species, con,
    fixElevation = True,
    fixSuitabilities = True,
    fixUnmappable = 'esa_cci'):
    # define id
    try:
        id = int(species)
    except:
        with con.cursor() as cur:
            cur.execute(f"SELECT taxonid from iucn_species where scientific_name = '{species}'")
            id = cur.fetchone()[0]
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

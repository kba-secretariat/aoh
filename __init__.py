
import tempfile
import iucn_modlib
import os
from . import lib
import traceback


def modeller(
    path,
    landc,
    dem,
    habs,
    dems,
    maskRast = None,
    maskVect = None,
    maskWhere = None,
    area = None,
    sid = None):
    """Model a sigle species

    if sid is provided, a summary csv file is provided. This is mainly for KBA use.

        parameters:
            path (str): The output file path.
            landc (str): The path to the landcover file.
            dem (str): The path to the DEM file.
            habs (list or tuples): A list of suitable habitat values in landc.
            dems (list or tuple): A list of suitable elevation bounds in dem.
            mask (str): The path to the mask file. Raster or vector.
            maskWhere (str): Optional. A query to apply to the mask file
                if this is a vector file.
            area (str): Optional. The path to the area file.
            sid (str): Optional. The path to the spatial id file.
    """
    # mask test
    if maskRast is None and maskVect is None:
        raise ValueError('at least one of maskRast or maskVect must be supplied')

    # In Windows we can't use NamedTemporaryFile, as you can't rewrite
    # a file which is already open. Instead we create a temp dir to use
    with tempfile.TemporaryDirectory() as tempdir:

        if maskRast is not None:
            mask = maskRast
        else:
            # get tmp maskfile address
            mask = os.path.join(tempdir, 'mask.tif')
            # write tmp maskfile
            lib.mask.makeMask(
                rangeFile = maskVect,
                template = landc,
                maskWhere = maskWhere,
                maskFile = mask,
                compress = False)

        # run model
        lib.mod.saveModel(
            path = path,
            landc = landc,
            dem = dem,
            mask = mask,
            habs = habs,
            dems = dems,
            area = area,
            sid = sid
            )


def serialModeller4KBA(species, path, landc, dem, mask, token = None, batchPath = None, conKBA = None, area = None, sid = None, filename = None):
    """Automatically create a species model.

    Suitable for serial modelling using the IUCN API.

    The `species` will be modelled once if the species is resident, or twice if
    it has different breeding/nonbreeding ranges or habitat suitabilities.
    All appropriate models will be writen in the `path` folder using the
    `species` parameter as prefix and appripriate suitability as suffix.
    E.g.
        Canis_lupus_resident.gpkg
        3746_resident.gpkg
        Ursus_maritimus_breeding.gpkg
        Ursus_maritimus_nonbreeding.gpkg
        22823_breeding.gpkg
        22823_nonbreeding.gpkg
    
    If `sid` is provided, a species output

        parameters:
            species (int, str, iucn_modlib.Taxon): The species' binomial, SIS taxon id,
            or an iucn_modlib.Taxon object.
            path (str): The file path of the folder where to write the file.
            landc (str): The file path to the landcover file
            dem (str): The file path to the DEM file.
            mask (str): The file path to the mask vector file.
            token (str): A valid IUCN API token.
            area (str): Optional. The file path to the area file.
            sid (str): Optional. The file path to the spatial id file.
            filename (str): Optional. The name of the output file without extension.
    """
    # Get and clean taxon object
    if isinstance(species, iucn_modlib.Taxon):
        taxon = species
        species = taxon.taxonid
    elif token is not None:
        taxon = lib.taxon.TaxonFactoryRedListAPI(species, token)
    elif batchPath is not None:
        taxon = lib.taxon.TaxonFactoryRedListBatch(species, lib.taxon.loadBatchSource(batchPath))
    elif conKBA is not None:
        if type(conKBA) == dict:
            import psycopg2
            conKBA = psycopg2.connect(
                host = conKBA["host"],
                database = conKBA["database"],
                user = conKBA["user"],
                password = conKBA["password"]
                )
        taxon = lib.taxon.TaxonFactoryKBA(species, conKBA)
    else:
        raise Exception('at least one of token, batchPath or conKBA must be provided')
    # Find if species is resident or seasonal
    habitatSeasons = lib.seasonality.habitatSeasonality(taxon)
    rangeSeasons = lib.seasonality.rangeSeasonality(mask, taxon.taxonid)
    seasons = list(set(habitatSeasons + rangeSeasons))
    if len(seasons) == 3:
        seasons = ('breeding', 'nonbreeding')
    elif len(seasons) == 2 and 'resident' in seasons:
        seasons = ('breeding', 'nonbreeding')
    # Run modeller
    for season in seasons:
        if season == 'resident':
            MP = iucn_modlib.ModelParameters(
                habMap = landc,
                translator = iucn_modlib.translator.toESACCI,
                elvMap = dem,
                srfMap = area,
                season = ('Resident', 'Seasonal Occurrence Unknown'),
                suitability = ('Suitable', 'Unknown'),
                majorImportance = ('Yes', 'No'),
                )
        elif season == 'breeding':
            MP = iucn_modlib.ModelParameters(
                habMap = landc,
                translator = iucn_modlib.translator.toESACCI,
                elvMap = dem,
                srfMap = area,
                season = ('Resident', 'Breeding Season', 'Seasonal Occurrence Unknown'),
                suitability = ('Suitable', 'Unknown'),
                majorImportance = ('Yes', 'No'),
                )
        elif season == 'nonbreeding':
            MP = iucn_modlib.ModelParameters(
                habMap = landc,
                translator = iucn_modlib.translator.toESACCI,
                elvMap = dem,
                srfMap = area,
                season = ('Resident', 'Non-Breeding Season', 'Seasonal Occurrence Unknown'),
                suitability = ('Suitable', 'Unknown'),
                majorImportance = ('Yes', 'No'),
                )
        try:
            if filename is None:
                filename = f'{species}_{season}'
            extension = 'tif' if sid is None else 'csv.gz'
            if os.path.join(path, f'{filename}.{extension}') not in os.listdir(path):
                modeller(
                    path = os.path.join(path, f'{filename}.{extension}'),
                    landc = MP.habMap,
                    dem = MP.elvMap,
                    habs = taxon.habitatCodes(MP),
                    dems = (taxon.elevation_lower, taxon.elevation_upper),
                    maskRast = None,
                    maskVect = mask,
                    maskWhere = f"id_no = {taxon.taxonid} and season in ('{season}', 'resident')",
                    area = MP.srfMap,
                    sid = sid
                    )
        #except Exception as e:
        #    print(f'ERROR: {taxon.scientific_name} ({taxon.taxonid}) {season} season: {e}')
        except Exception:
            traceback.print_exc()


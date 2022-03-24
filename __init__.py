
import tempfile
import iucn_modlib
from os.path import join as path_join
from . import lib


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
    else:
        if maskRast is not None:
            mask = maskRast
        else:
            # get tmp maskfile address
            maskTemp = tempfile.NamedTemporaryFile()
            # write tmp maskfile
            lib.mask.makeMask(
                rangeFile = maskVect,
                template = landc,
                maskWhere = maskWhere,
                maskFile = maskTemp.name,
                compress = False)
            mask = maskTemp.name
    # run model
    lib.mod.saveModelSummary(
        path = path,
        landc = landc,
        dem = dem,
        mask = mask,
        habs = habs,
        dems = dems,
        area = area,
        sid = sid
        )
    # delete tmp maskfile if exists
    maskTemp.close()


def serialModeller4KBA(species, path, landc, dem, mask, token, area = None, sid = None, filename = None):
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
            species (int or str): The species' binomial or SIS taxon id.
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
    taxon = lib.taxon.TaxonFactoryIUCN(species, token)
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
        print(f'modelling {season}')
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
            extension = 'tif' if sid is None else 'csv'
            modeller(
                path = path_join(path, f'{filename}.{extension}'),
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
        except Exception as e:
            #print(e)
            print(f'ERROR: {taxon.scientific_name} ({taxon.taxonid}) {season} season: {e}')


#############
# Scrapbook #
#############

#def readLine(raster, offset, band=1):
#    '''Read a line (row) from a raster
#    
#    offset to read the first line: 0
#    offset to read the 10th line: 9
#    '''
#    output = raster.GetRasterBand(band).ReadAsArray(
#        xoff = 0,
#        yoff = offset,
#        win_xsize = raster.RasterXSize,
#        win_ysize = 1
#        ).tolist()[0]
#    return output


#readLine(landc, 1)[:10]
#readLine(dem,   1)[:10]
#readLine(area,  1)[:10]
#readLine(sf7id, 1)[:10]


#def aohLineModeller(landc, dem, area, mask, landcClasses, demBounds):
#	'''Model a vector of area values
#
#	Returns a vector of area values where the area value from area is set to 0
#	if one of the following occurs:
#	    the value in landc is not in landcClasses,
#	    the value in dem is not within the value in demBounds,
#	    the mask is not 1.
#	'''


#tmpDir = tempfile.gettempdir()


#def aohModeller(landcFile, demFile, areaFile, rangeFile, maskWhere, maskFolder, sf7idFile):
#
#    # test files for congruency
#    with gdal.Open(landcFile, gdal.GA_ReadOnly) as landc:
#        for f in (demFile, areaFile, sf7idFile):
#            with gdal.Open(f, gdal.GA_ReadOnly) as f:
#                if landc.GetGeoTransform() != f.GetGeoTransform():
#                    raise Exception(f"Extents and resolution don't match for \
#                        {landc.GetDescritpion()} and {f.GetDescription()}")
#
#    # create temporary maskFile
#    maskFile = tempfile.SpooledTemporaryFile()
#
#    # open files
#    landc = gdal.Open(landcFile, gdal.GA_ReadOnly)
#    dem   = gdal.Open(demFile,   gdal.GA_ReadOnly)
#    area  = gdal.Open(areaFile,  gdal.GA_ReadOnly)
#    sf7id = gdal.Open(sf7idFile, gdal.GA_ReadOnly)
#    mask  = gdal.Open(maskFile,  gdal.GA_ReadOnly)




#landcFile = 'esacci_2020.tif'
#demFile   = 'esacci_dem.tif'
#areaFile  = 'esacci_area_64_lzw.tif'
#sf7idFile = 'esacci_sf7id_lzw.tif'
#rangeFile = 'rl2021.3.resident.gpkg'
#maskWhere = 'id_no = 39994'
#maskWhere = 'id_no = 2477'

#landc = gdal.Open(landcFile, gdal.GA_ReadOnly)
#dem   = gdal.Open(demFile,   gdal.GA_ReadOnly)
#area  = gdal.Open(areaFile,  gdal.GA_ReadOnly)
#sf7id = gdal.Open(sf7idFile, gdal.GA_ReadOnly)
#mask  = gdal.Open(maskFile,  gdal.GA_ReadOnly)



#makeMask('rl2021.3.resident.gpkg', 'esacci_2020.tif', 'id_no=39994', 'gorilla_beringei.binary.tif')
#makeMask('rl2021.3.resident.gpkg', 'esacci_2020.tif', 'id_no=2477', 'blue_whale.binary.tif')









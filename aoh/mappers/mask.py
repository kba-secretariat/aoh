from osgeo import gdal, ogr
from math import floor, ceil


def layerExtents(layer):
    layer.ResetReading()
    nFeatures = layer.GetFeatureCount()
    if nFeatures == 0:
        raise Exception("Layer has no features")
    extents = None
    for i in range(nFeatures):
        f = layer.GetNextFeature()
        if i == 0:
            extents = {
                'xMin':f.GetGeometryRef().GetEnvelope()[0],
                'xMax':f.GetGeometryRef().GetEnvelope()[1],
                'yMin':f.GetGeometryRef().GetEnvelope()[2],
                'yMax':f.GetGeometryRef().GetEnvelope()[3]
                }
        else:
            extents = {
                'xMin':min(extents['xMin'],f.GetGeometryRef().GetEnvelope()[0]),
                'xMax':max(extents['xMax'],f.GetGeometryRef().GetEnvelope()[1]),
                'yMin':min(extents['yMin'],f.GetGeometryRef().GetEnvelope()[2]),
                'yMax':max(extents['yMax'],f.GetGeometryRef().GetEnvelope()[3])
                }
        del f
    return extents


def getXYcellPar(raster, vectorExtents, xy):
    '''Gets the x or y offset, resolution and size of a vector layer's overlap with a raster

        Parameters:
        raster: a gdal raster object
        vectorExtents: a Vector extent list [Xmin, Xmax, Ymin, Ymax]
        xy: a string; either 'x' or 'y'

        Returns:
            dictionary: {
                cell-rounded start coordinate, of overlap,
                cell resolution,
                cell offset to read from template,
                number of cells to read in (x, y) coordinate axis
                }

        X offset is counted from left to right. The first column is at offset 0.
        Y offset is counted from top to bottom. The first row is at offset 0.
    '''
    # in x, values go from low to high:  1 ->  2
    # in y, values go from high to low: -1 -> -2
    # so invert them to perform calculations, and re-invert them in return
    if xy in ('x', 'X'):
        rStart = raster.GetGeoTransform()[0] # left of raster
        vStart = vectorExtents['xMin']       # left of vector
        vEnd   = vectorExtents['xMax']       # right of vector
        rStep  = raster.GetGeoTransform()[1] # x resolution
    elif xy in ('y', 'Y'):
        rStart = -raster.GetGeoTransform()[3] # top of raster (inverted)
        vStart = -vectorExtents['yMax']       # top of vector (inverted)
        vEnd   = -vectorExtents['yMin']       # bottom of the vector (inverted)
        rStep  = -raster.GetGeoTransform()[5] # y resolution (inverted)
    #if xy in ('x', 'X'):
    #    rStart = raster.GetGeoTransform()[0] # left of raster
    #    rEnd   = raster.GetGeoTransform()[0] + (raster.GetGeoTransform()[1] * raster.RasterXSize)
    #    vStart = max(vectorExtents['xMin'], rStart) # left of vector but in raster
    #    vEnd   = min(vectorExtents['xMax'], rEnd)   # right of vector but in raster
    #    rStep  = raster.GetGeoTransform()[1] # x resolution
    #elif xy in ('y', 'Y'):
    #    rStart = -raster.GetGeoTransform()[3] # top of raster (inverted)
    #    rEnd   = -raster.GetGeoTransform()[0] + (-raster.GetGeoTransform()[5] * raster.RasterYSize)
    #    vStart = max(-vectorExtents['yMax'], rStart) # top of vector (inverted) but in raster
    #    vEnd   = min(-vectorExtents['yMin'], rEnd)   # bottom of the vector (inverted) but in raster
    #    rStep  = -raster.GetGeoTransform()[5] # y resolution (inverted)
    # calculations
    cellStart = rStart + (rStep * floor((vStart - rStart) / rStep))
    cellEnd   = rStart + (rStep *  ceil((vEnd   - rStart) / rStep))
    cellReadSize   = ceil((cellEnd - cellStart) / rStep)
    cellReadOffset = floor((cellStart - rStart) / rStep)
    # return
    if xy in ('x', 'X'):
        return {
            'offsetCoord'    : cellStart,      # cell-rounded start coordinates of overlap
            'resolution'     : rStep,          # cell resolution
            'cellReadOffset' : cellReadOffset, # template read offset in cells,
            'cellReadSize'   : cellReadSize    # template read size in cells
            }
    elif xy in ('y', 'Y'):
        return {
            'offsetCoord'    : -cellStart,      # cell-rounded start coordinates of overlap
            'resolution'     : -rStep,          # cell resolution
            'cellReadOffset' : -cellReadOffset, # template read offset in cells,
            'cellReadSize'   :  cellReadSize    # template read size in cells (do not invert)
            }
    else:
        raise ValueError('xy must be one of x y X Y')


def make_mask(input_vector, output_raster, template, mask_where=None, compress = False):
    '''Make a raster mask file that aligns with the raster template

    mask_where must be a sql filter such as
    "presence in (1,2) and origin = 1 and seasonal in (1,2)"

    This script is about 10x faster than
    gdal.Warp(
        output_raster,
        template,
        cutlineDSName = input_vector,
        cutlineWhere = maskWhere,
        cropToCutline = True,
        options=["ALL_TOUCHED=TRUE","NBITS=1"]
        )
    '''
    # open raster layer for reading
    template = gdal.Open(template, gdal.GA_ReadOnly)
    # open vector layer and set layer filter
    src = ogr.Open(input_vector, 0)
    mask_layer = src.GetLayer()
    if mask_where:
        mask_layer.SetAttributeFilter(mask_where)
    # extents and offsets
    vExtents = layerExtents(mask_layer) # [Xmin, Xmax, Ymin, Ymax]
    xCellPars = getXYcellPar(template, vExtents, xy='X')
    yCellPars = getXYcellPar(template, vExtents, xy='Y')
    # Initialize output raster
    opts = ['NBITS=1', 'COMPRESS=LZW'] if compress else ['NBITS=1']
    outputDataset = gdal.GetDriverByName('GTiff').Create(
                       output_raster,
                       xCellPars['cellReadSize'],
                       yCellPars['cellReadSize'],
                       1,
                       gdal.GDT_Byte, opts)
    outputDataset.SetGeoTransform((
        xCellPars['offsetCoord'], xCellPars['resolution'], 0.0,
        yCellPars['offsetCoord'], 0.0, yCellPars['resolution']
        ))
    outputDataset.SetProjection(template.GetProjection())
    ## Rasterize filtered layer
    gdal.RasterizeLayer(outputDataset, [1], mask_layer, burn_values=[1],
        options=["ALL_TOUCHED=TRUE"])

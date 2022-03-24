from osgeo import gdal
import numpy
import collections


def rasterArrayWindow(template, mask):
    ''' return a template's window parameters according to a raster mask

    Given two rasters that are assumed to have aligned pixels but different extents,
    return parameters that describe the window of overlap between the mask and the template.
    The mask is assumed to be contained within the template.

        Parameters:
    template: the file address of a template raster
    mask: the file address of a mask raster

    Returns:
        dictionary: {
            xoff: int, the horizontal pixel offset, left to right
            yoff: int, the vertical pixel offset, top to bottom
            win_xsize: int, the number of horizontal pixels to read
            win_ysize: int, the number of vertical pixels to read
            }
    '''
    # open file GeoTransforms
    tGT = gdal.Open(template, gdal.GA_ReadOnly).GetGeoTransform()
    mGT = gdal.Open(mask, gdal.GA_ReadOnly).GetGeoTransform()
    # test resolutions
    if tGT[1] != mGT[1] or tGT[5] != mGT[5]:
        raise Exception('X and/or Y resolution mismatch')
    # test alignments TODO
    # calculate outputs
    output = {
        'xoff':  (mGT[0] - tGT[0]) / tGT[1],
        'yoff':  (mGT[3] - tGT[3]) / tGT[5],
        'xsize': gdal.Open(mask, gdal.GA_ReadOnly).RasterXSize,
        'ysize': gdal.Open(mask, gdal.GA_ReadOnly).RasterYSize
        }
    # return
    return output


def saveModel(path, landc, dem, mask, habs, dems, area = None):
    '''Writes a model output to file
    
        Parameters:
            path (str): path of the output map
            landc (str): path to the land-cover map
            dem (str): path to the dem map
            mask (str): path to the mask map
            habs (list or tuple): list of suitable land-cover codes
            dems (list of tuple): list of suitable elevation bounds
            area (str): path to the area map (optional). If supplied, the output
                map will have each suitable pixel's area written in. Otherwise,
                the map will be 1-bit encoded binary.
    '''
    # Get overlap window
    window = rasterArrayWindow(landc, mask)
    # Open input layers
    landc = gdal.Open(landc, gdal.GA_ReadOnly)
    landcBand = landc.GetRasterBand(1)
    dem   = gdal.Open(dem,   gdal.GA_ReadOnly)
    demBand = dem.GetRasterBand(1)
    mask  = gdal.Open(mask,  gdal.GA_ReadOnly)
    maskBand = mask.GetRasterBand(1)
    if area is not None:
        area  = gdal.Open(area,  gdal.GA_ReadOnly)
        areaBand = area.GetRasterBand(1)
    # Initialize output raster
    if area is None:
        outputDataset = gdal.GetDriverByName('GTiff').Create(
            path,
            xsize = mask.RasterXSize,
            ysize = mask.RasterYSize,
            bands = 1,
            eType = gdal.GDT_Byte,
            options = ['NBITS=1', 'COMPRESS=LZW']
            )
    else:
        outputDataset = gdal.GetDriverByName('GTiff').Create(
            path,
            xsize = mask.RasterXSize,
            ysize = mask.RasterYSize,
            bands = 1,
            eType = gdal.GDT_Float32,
            options = ['COMPRESS=LZW']
            )
    outputDataset.SetGeoTransform(mask.GetGeoTransform())
    outputDataset.SetProjection(mask.GetProjection())
    outputBand = outputDataset.GetRasterBand(1)
    outputBand.SetNoDataValue(0)
    # row loop
    for subYOffset in range(mask.RasterYSize):
        subLandc = numpy.isin(
            landcBand.ReadAsArray(
                window['xoff'],
                window['yoff']+subYOffset,
                window['xsize'],
                1
                ),
            habs
            )
        subDem = demBand.ReadAsArray(
            window['xoff'],
            window['yoff']+subYOffset,
            window['xsize'],
            1
            )
        subDem = numpy.logical_and(subDem >= min(dems), subDem <= max(dems))
        subMask = maskBand.ReadAsArray(
            0,
            subYOffset,
            window['xsize'],
            1
            )
        if area is not None:
            subArea = areaBand.ReadAsArray(
                window['xoff'],
                window['yoff']+subYOffset,
                window['xsize'],
                1
                )
        # process and write subset output
        if area is not None:
            outputBand.WriteArray(
                subLandc * subDem * subArea * subMask,
                xoff = 0,
                yoff = subYOffset
                )
        else:
            outputBand.WriteArray(
                subLandc * subDem * subMask,
                xoff = 0,
                yoff = subYOffset
                )
    outputDataset = None


def saveModelSummary(path, landc, dem, mask, habs, dems, area = None, sid = None):
    '''Writes a model output to file
    
        Parameters:
            path (str): path of the output map or summary file.
            landc (str): path to the land-cover map.
            dem (str): path to the dem map.
            mask (str): path to the mask map.
            habs (list or tuple): list of suitable land-cover codes.
            dems (list of tuple): list of suitable elevation bounds.
            area (str): path to the area map (optional). If supplied (and no sid
                is provided), the output map will have each suitable pixel's
                area written in. Otherwise, the map will be 1-bit encoded binary.
            sid (str): path to the spatial id file. Requires the area parameter.
                If supplied, a summary output file that matches id values to the
                total area per id will be returned.
    '''
    # Tests
    if sid is not None and area is None:
        raise ValueError('The area file must be provided for summary outputs.')
    # Get overlap window
    window = rasterArrayWindow(landc, mask)
    # Open input layers
    landc = gdal.Open(landc, gdal.GA_ReadOnly)
    landcBand = landc.GetRasterBand(1)
    dem   = gdal.Open(dem,   gdal.GA_ReadOnly)
    demBand = dem.GetRasterBand(1)
    mask  = gdal.Open(mask,  gdal.GA_ReadOnly)
    maskBand = mask.GetRasterBand(1)
    if area is not None:
        area  = gdal.Open(area,  gdal.GA_ReadOnly)
        areaBand = area.GetRasterBand(1)
    if sid is not None:
        sid  = gdal.Open(sid,  gdal.GA_ReadOnly)
        sidBand = sid.GetRasterBand(1)
    # Initialize output raster
    if sid is None:
        if area is None:
            outputDataset = gdal.GetDriverByName('GTiff').Create(
                path,
                xsize = mask.RasterXSize,
                ysize = mask.RasterYSize,
                bands = 1,
                eType = gdal.GDT_Byte,
                options = ['NBITS=1', 'COMPRESS=LZW']
                )
        else:
            outputDataset = gdal.GetDriverByName('GTiff').Create(
                path,
                xsize = mask.RasterXSize,
                ysize = mask.RasterYSize,
                bands = 1,
                eType = gdal.GDT_Float32,
                options = ['COMPRESS=LZW']
                )
        outputDataset.SetGeoTransform(mask.GetGeoTransform())
        outputDataset.SetProjection(mask.GetProjection())
        outputBand = outputDataset.GetRasterBand(1)
    else:
        summaryKeys  = numpy.array([], dtype = int)
        summaryRange = numpy.array([], dtype = float)
        summaryAoh   = numpy.array([], dtype = float)
    # Row loop
    for subYOffset in range(mask.RasterYSize):
        subLandc = numpy.isin(
            landcBand.ReadAsArray(
                window['xoff'],
                window['yoff']+subYOffset,
                window['xsize'],
                1
                ),
            habs
            )
        subDem = demBand.ReadAsArray(
            window['xoff'],
            window['yoff']+subYOffset,
            window['xsize'],
            1
            )
        subDem = numpy.logical_and(subDem >= min(dems), subDem <= max(dems))
        subMask = maskBand.ReadAsArray(
            0,
            subYOffset,
            window['xsize'],
            1
            )
        if area is not None:
            subArea = areaBand.ReadAsArray(
                window['xoff'],
                window['yoff']+subYOffset,
                window['xsize'],
                1
                )
        if sid is not None:
            subSID = sidBand.ReadAsArray(
                window['xoff'],
                window['yoff']+subYOffset,
                window['xsize'],
                1
                )
        # process map or summary subset output
        if sid is None:
            # map output
            if area is not None:
                outputBand.WriteArray(
                    subLandc * subDem * subArea * subMask,
                    xoff = 0,
                    yoff = subYOffset
                    )
            else:
                outputBand.WriteArray(
                    subLandc * subDem * subMask,
                    xoff = 0,
                    yoff = subYOffset
                    )
        else:
            # summary output
            loopKeys, loopIndex = numpy.unique(subSID, return_inverse=True)
            loopRange = numpy.bincount(loopIndex, (subMask * subArea).flatten())
            loopAoh   = numpy.bincount(loopIndex, (subLandc * subDem * subMask * subArea).flatten())
            summaryKeys  = numpy.append(summaryKeys, loopKeys)
            summaryRange = numpy.append(summaryRange, loopRange)
            summaryAoh   = numpy.append(summaryAoh, loopAoh)
            print(loopKeys)
            print(summaryKeys)
            del loopIndex, loopKeys, loopRange, loopAoh
    # Cleanup
    if sid is None:
        # Close output database
        outputDataset = None
    else:
        # Summarise looped keys and values
        outputKeys, outputIndex = numpy.unique(summaryKeys, return_inverse=True)
        outputRange = numpy.bincount(outputIndex, summaryRange)
        outputAoh   = numpy.bincount(outputIndex, summaryAoh)
        # write summarised output
        print(outputKeys)
        print(outputRange)
        print(outputAoh)
        print(numpy.column_stack((
                outputKeys,
                outputRange,
                outputAoh
                )))
        numpy.savetxt(
            path,
            numpy.column_stack((
                outputKeys,
                outputRange,
                outputAoh
                )),
            header    = 'sid,range,aoh',
            comments  = '',
            delimiter = ','
            )

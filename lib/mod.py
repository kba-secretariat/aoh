from osgeo import gdal
import numpy
import pandas
import gzip
from os import remove as os_remove


def rasterArrayWindow(template, mask):
    ''' return a template's window parameters according to a raster mask

    Given two rasters that are assumed to have aligned pixels but different
    extents, return parameters that describe the window of overlap between the
    mask and the template. The mask is assumed to be contained within the
    template.

    WARNING:
        If supplied, sid must describe contiguous areas. Otherwise, the output
        summary may contain multiple lines for the same spatial id.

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


#def saveModel(path, landc, dem, mask, habs, dems, area = None):
#    '''Writes a model output to file
#    
#        Parameters:
#            path (str): path of the output map
#            landc (str): path to the land-cover map
#            dem (str): path to the dem map
#            mask (str): path to the mask map
#            habs (list or tuple): list of suitable land-cover codes
#            dems (list of tuple): list of suitable elevation bounds
#            area (str): path to the area map (optional). If supplied, the output
#                map will have each suitable pixel's area written in. Otherwise,
#                the map will be 1-bit encoded binary.
#    '''
#    # Get overlap window
#    window = rasterArrayWindow(landc, mask)
#    # Open input layers
#    landc = gdal.Open(landc, gdal.GA_ReadOnly)
#    landcBand = landc.GetRasterBand(1)
#    dem   = gdal.Open(dem,   gdal.GA_ReadOnly)
#    demBand = dem.GetRasterBand(1)
#    mask  = gdal.Open(mask,  gdal.GA_ReadOnly)
#    maskBand = mask.GetRasterBand(1)
#    if area is not None:
#        area  = gdal.Open(area,  gdal.GA_ReadOnly)
#        areaBand = area.GetRasterBand(1)
#    # Initialize output raster
#    if area is None:
#        outputDataset = gdal.GetDriverByName('GTiff').Create(
#            path,
#            xsize = mask.RasterXSize,
#            ysize = mask.RasterYSize,
#            bands = 1,
#            eType = gdal.GDT_Byte,
#            options = ['NBITS=1', 'COMPRESS=LZW']
#            )
#    else:
#        outputDataset = gdal.GetDriverByName('GTiff').Create(
#            path,
#            xsize = mask.RasterXSize,
#            ysize = mask.RasterYSize,
#            bands = 1,
#            eType = gdal.GDT_Float32,
#            options = ['COMPRESS=LZW']
#            )
#    outputDataset.SetGeoTransform(mask.GetGeoTransform())
#    outputDataset.SetProjection(mask.GetProjection())
#    outputBand = outputDataset.GetRasterBand(1)
#    outputBand.SetNoDataValue(0)
#    # row loop
#    for subYOffset in range(mask.RasterYSize):
#        subLandc = numpy.isin(
#            landcBand.ReadAsArray(
#                window['xoff'],
#                window['yoff']+subYOffset,
#                window['xsize'],
#                1
#                ),
#            habs
#            )
#        subDem = demBand.ReadAsArray(
#            window['xoff'],
#            window['yoff']+subYOffset,
#            window['xsize'],
#            1
#            )
#        subDem = numpy.logical_and(subDem >= min(dems), subDem <= max(dems))
#        subMask = maskBand.ReadAsArray(
#            0,
#            subYOffset,
#            window['xsize'],
#            1
#            )
#        if area is not None:
#            subArea = areaBand.ReadAsArray(
#                window['xoff'],
#                window['yoff']+subYOffset,
#                window['xsize'],
#                1
#                )
#        # process and write subset output
#        if area is not None:
#            outputBand.WriteArray(
#                subLandc * subDem * subArea * subMask,
#                xoff = 0,
#                yoff = subYOffset
#                )
#        else:
#            outputBand.WriteArray(
#                subLandc * subDem * subMask,
#                xoff = 0,
#                yoff = subYOffset
#                )
#    outputDataset = None


def saveModel(path, landc, dem, mask, habs, dems, area = None, sid = None):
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
        outputBand.SetNoDataValue(0)
    else:
        summaryKeys  = numpy.array([], dtype = int)
        summaryRange = numpy.array([], dtype = float)
        summaryAoh   = numpy.array([], dtype = float)
    # Row loop
    for subYOffset in range(mask.RasterYSize):
        #print(f'Row {subYOffset +1} of {mask.RasterYSize}')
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
                ).astype(int)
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
            # compact line

            #######################
            # Black Magic be here #
            #######################
            # mask loop inputs
            subSID   = subSID[subMask.astype(bool)]
            subLandc = subLandc[subMask.astype(bool)]
            subDem   = subDem[subMask.astype(bool)]
            subArea  = subArea[subMask.astype(bool)]

            # find the index of summaryKeys values that DO NOT APPEAR in subSID.
            doneIndex = numpy.isin(summaryKeys, subSID, assume_unique = False, invert = True)

            # these Keys, Ranges and Aoh will be assumed to be completely
            # summarized and written to disk.
            pandas.DataFrame(
                list(zip(
                    summaryKeys[doneIndex],
                    summaryRange[doneIndex],
                    summaryAoh[doneIndex]
                    )),
                    columns = ['sid', 'range', 'aoh']
                    ).to_csv(
                        path,
                        mode = 'w' if subYOffset == 0 else 'a',
                        header = subYOffset == 0,
                        index = False)
            
            # the others will be used to overwirte the summary arrays
            notDoneIndex = numpy.invert(doneIndex)
            summaryKeys  = summaryKeys[notDoneIndex]
            summaryRange = summaryRange[notDoneIndex]
            summaryAoh   = summaryAoh[notDoneIndex]

            # extend summaryKeys with the arrays from the loop
            summaryKeys  = numpy.append(summaryKeys, subSID)
            summaryRange = numpy.append(summaryRange, subArea)
            summaryAoh   = numpy.append(summaryAoh, (subArea * subLandc * subDem))

            # summarise Keys, Range and Aoh
            summaryKeys, summaryIndex = numpy.unique(summaryKeys, return_inverse=True)
            summaryRange = numpy.bincount(summaryIndex, summaryRange)
            summaryAoh   = numpy.bincount(summaryIndex, summaryAoh)

    # Cleanup
    if sid is None:
        # Close output database
        outputDataset = None
    else:
        # write final summarised output
        pandas.DataFrame(
            list(zip(
                summaryKeys,
                summaryRange,
                summaryAoh
                )),
            columns = ['sid', 'range', 'aoh']
            ).to_csv(path, mode = 'a', header = False, index = False)
        # Compress
        with open(path) as f_in:
            with gzip.open(f'{path}.gz', 'wt') as f_out:
                f_out.writelines(f_in)
        os_remove(path)
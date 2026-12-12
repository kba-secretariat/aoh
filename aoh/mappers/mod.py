from osgeo import gdal
import numpy
import pandas
import os
import gzip
import shutil

gdal.UseExceptions()

def rasterArrayWindow(template, mask):
    ''' return a template's window parameters according to a raster mask

    Given two rasters that are assumed to have aligned pixels but different
    extents, return parameters that describe the window of overlap between the
    mask and the template. The mask is not assumed to be entirely within the
    template, but only the overlap window will be processed.

    From https://gdal.org/en/latest/tutorials/geotransforms_tut.html
    GT(0) x-coordinate of the upper-left corner of the upper-left pixel.
    GT(1) w-e pixel resolution / pixel width.
    GT(2) row rotation (typically zero).
    GT(3) y-coordinate of the upper-left corner of the upper-left pixel.
    GT(4) column rotation (typically zero).
    GT(5) n-s pixel resolution / pixel height (negative value for a north-up image).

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
    template_dataset = gdal.Open(template, gdal.GA_ReadOnly)
    tGT= template_dataset.GetGeoTransform()
    mask_dataset = gdal.Open(mask, gdal.GA_ReadOnly)
    mGT = mask_dataset.GetGeoTransform()
    # test resolutions
    if tGT[1] != mGT[1] or tGT[5] != mGT[5]:
        raise Exception('X and/or Y resolution mismatch')
    # test alignments # cannot be currently guaranteed due to rounding error.
    #if (tGT[0]-mGT[0])%tGT[1] != 0 or (tGT[3]-mGT[3])%tGT[5] != 0:
    #    raise Exception('Horizontal and/or Vertical disalignment')
    # test rotations
    if tGT[2] != mGT[2] or tGT[4] != mGT[4]:
        raise Exception('Row and/or Column rotation mismatch')
    
    # calculate overlap window XY extents and resolutions
    windowXres = tGT[1]
    windowXmin = max(tGT[0],mGT[0])
    windowXmax = min(
        tGT[0] + (tGT[1] * template_dataset.RasterXSize),
        mGT[0] + (mGT[1] *     mask_dataset.RasterXSize)
        )
    windowXsiz = int((windowXmax - windowXmin) / abs(windowXres))

    windowYres = tGT[5]
    windowYmax = min(tGT[3],mGT[3])
    windowYmin = max(
        tGT[3] + (tGT[5] * template_dataset.RasterXSize),
        mGT[3] + (mGT[5] *     mask_dataset.RasterXSize)
        )
    windowYsiz = int((windowYmax - windowYmin) / abs(windowYres))
    
    # calculate outputs
    output = {
        'xoff':  (windowXmin - tGT[0]) / tGT[1],
        'yoff':  (windowYmax - tGT[3]) / tGT[5],
        'xsize': windowXsiz,
        'ysize': windowYsiz
        }
    
    # return
    return output


def model_engine(output, metadata = {}, layers = [], sid = None, return_sum = False):
    '''Writes a model output to file

        WARNING:
        If supplied, sid must describe contiguous areas. Otherwise, the output
        summary may contain multiple lines for the same spatial id.

    
        Parameters:
            output (str): Path of the output map or summary file.
            metadata (dict): Metadata for the output file.
            layers (list): A list of ModelLayer objects.
            sid (str): Optional. Path to the spatial id file. Requires the area
                parameter. If supplied, a summary output file that matches id
                values to the total area per id will be returned. Sid assumes
                that both a dem and landcover layer will be provided as
                additional arguments.
            return_sum (bool): Optional. If true the function will return the
                output's sum, independently of where the output was written.
                Write to /dev/null to only obtain the sum. For sid runs, the AOH
                sum will be returned.

        All supplied files are expected to be aligned with each other
    '''

    # Only 1 layer mask supported for now. A mask is a raster with the 'mask'
    # treatment, or any type of vector-based layer
    mask = [layer for layer in layers if layer.treatment == 'mask']
    if len(mask) == 1:
        mask = mask[0]
        mask.open = gdal.Open(mask.path,  gdal.GA_ReadOnly)
        mask.band = mask.open.GetRasterBand(1)
    else:
        raise NotImplementedError('Exactly one mask layer must be supplied for the current implementation')

    # Open input layers
    layers = [layer for layer in layers if layer.treatment not in ('mask')]
    for layer in layers:
        layer.window = rasterArrayWindow(layer.path, mask.path) # window between layers and mask for future use
        layer.open = gdal.Open(layer.path,  gdal.GA_ReadOnly)
        layer.band = layer.open.GetRasterBand(1)

    if layers:
        window = layers[0].window
    else:
        window = rasterArrayWindow(mask.path, mask.path) # window is always needed
    
    # Open specially treated sid layer
    if sid:
        sid      = gdal.Open(sid,  gdal.GA_ReadOnly)
        sid_band = sid.GetRasterBand(1)

    # Initialize the output sum if requested
    if return_sum:
        output_sum = 0
    
    # Initialize output raster OR the summary arrays
    if sid:
        # raise error for unsupported sid extensions
        if not output.endswith(('.csv', '.csv.gz')):
            raise ValueError(f"Only '.csv' or '.csv.gz' are supported outputs with sid {os.path.splitext(output)[1]}.")
        # initialize summary arrays
        summary_keys  = numpy.array([], dtype = int)
        summary_range = numpy.array([], dtype = float)
        summary_aoh   = numpy.array([], dtype = float)
        # write the empty .part to disk (effectively only writes header)
        # so that at the end we can write with "mode = 'a'" and "header = False"
        # without checking if it is the first in the loop at every iteration.
        pandas.DataFrame(columns = ['sid', 'range', 'aoh']).to_csv(
            f'{output}.part',
            mode        = 'w',
            header      = True,
            index       = False#,
            #compression = 'gzip'
            )

    else:
        if not output.endswith('.tif'):
            output = f'{os.path.splitext(output)[0]}.tif' # only .tif supported
        if any([layer.treatment =='weight' for layer in layers]):
            outputDataset = gdal.GetDriverByName('GTiff').Create(
                f'{output}.part',
                xsize = mask.open.RasterXSize,
                ysize = mask.open.RasterYSize,
                bands = 1,
                eType = gdal.GDT_Float32,
                options = ['COMPRESS=LZW']
                )
        else:
            outputDataset = gdal.GetDriverByName('GTiff').Create(
                f'{output}.part',
                xsize = mask.open.RasterXSize,
                ysize = mask.open.RasterYSize,
                bands = 1,
                eType = gdal.GDT_Byte,
                options = ['NBITS=1', 'COMPRESS=LZW']
                )
        outputDataset.SetMetadata(metadata)
        outputDataset.SetGeoTransform(mask.open.GetGeoTransform())
        outputDataset.SetProjection(mask.open.GetProjection())
        outputBand = outputDataset.GetRasterBand(1)
        outputBand.SetNoDataValue(0)
    
    # Define a function to read a layer's strip
    def read_layer_strip(layer, strip):
        strip_array = layer.band.ReadAsArray(*strip)
        if layer.treatment in ('mask', 'weight'):
            return strip_array
        elif layer.treatment == 'discrete':
            return numpy.isin(strip_array, layer.values)
        elif layer.treatment == 'interval':
            return numpy.logical_and(
                strip_array >= min(layer.values),
                strip_array <= max(layer.values)
                )
        else:
            raise NotImplementedError("Available treatments are 'discrete' and 'interval'.")
    
    # Row loop
    for subYOffset in range(mask.open.RasterYSize):
        
        # define array read parameters
        read_strip = [window['xoff'], window['yoff']+subYOffset, window['xsize'], 1]
        mask_strip = [0, subYOffset, window['xsize'], 1]
        
        # read mask array(s)
        # if the area layer is provided, the mask will be float (suitable pixel area)
        # if the area layer is not provided, the mask will be binary (suitable pixel)
        mask_array = []
        if mask:
            mask_array.append(read_layer_strip(mask,mask_strip))
        for layer in layers:
            if layer.treatment == 'weight':
                mask_array.append(read_layer_strip(layer,read_strip))

        # read layer arrays
        layer_array = [read_layer_strip(layer,read_strip) for layer in layers if layer.treatment in ('discrete', 'interval')]

        # process map or summary subset output
        if not sid:
            # map output
            outputArray = numpy.prod((mask_array + layer_array), axis=0)
            outputBand.WriteArray(
                    outputArray,
                    xoff = 0,
                    yoff = subYOffset
                    )
            if return_sum:
                output_sum += numpy.sum(outputArray)
        else:
            # read sid array
            sid_array = sid_band.ReadAsArray(*read_strip).astype(int) 

            # compact line

            #######################
            # Black Magic be here #
            #######################

            # Find the index of summary_keys values that appear in sid_array
            # (not yet completed), and those that can be written (completed and
            # with data).
            #
            # Values in summary_keys are keys already scanned.
            # Values in sid_array are new scanned keys.
            # Some ranges (masks) may be disjunct, meaning that if keys are
            # masked on the range, they may reappear down the line.
            # Two solutions:
            #     - do not mask inputs - This has been adopted
            #           mask the summary_range summary_aoh appends by selecting
            #           where summary_range>0.0
            #     - reconcile
            #           reconcile the .gz after creation.
            notDoneIndex = numpy.isin(summary_keys, sid_array, assume_unique = False)
            toWriteIndex = numpy.logical_and(numpy.invert(notDoneIndex), summary_range>0.0)

            pandas.DataFrame(
                list(zip(
                    summary_keys[toWriteIndex],
                    summary_range[toWriteIndex],
                    summary_aoh[toWriteIndex]
                    )),
                columns = ['sid', 'range', 'aoh']
                #).to_csv(f'{output}.part', mode = 'a', header = False, index = False, compression='gzip')
                ).to_csv(f'{output}.part', mode = 'a', header = False, index = False)

            if return_sum:
                output_sum += numpy.sum(summary_aoh[toWriteIndex])
            
            # the others will be used to overwrite the summary arrays
            summary_keys  = summary_keys[notDoneIndex]
            summary_range = summary_range[notDoneIndex]
            summary_aoh   = summary_aoh[notDoneIndex]

            # extend summary_keys with the arrays from the loop
            summary_keys  = numpy.append(summary_keys, sid_array)
            #summary_range = numpy.append(summary_range, (subArea * subMask))
            #summary_aoh   = numpy.append(summary_aoh, (subArea * subLandc * subDem * subMask))
            summary_range = numpy.append(summary_range, numpy.prod(mask_array, axis=0))
            summary_aoh   = numpy.append(summary_aoh,   numpy.prod((mask_array + layer_array), axis=0))
            
            # summarise Keys, Range and Aoh
            # summary_index keeps everything in order
            summary_keys, summary_index = numpy.unique(summary_keys, return_inverse=True)
            summary_range = numpy.bincount(summary_index, summary_range)
            summary_aoh   = numpy.bincount(summary_index, summary_aoh)

    # Cleanup after all the loops
    if not sid:
        # Close output database
        outputDataset = None
        os.rename(f'{output}.part', output)
        if return_sum:
            return output_sum
        else:
            return output
    else:
        # rename file
        #output = f'{os.path.splitext(output)[1]}.csv.gz'
        # write final summarised output
        pandas.DataFrame(
            list(zip(
                summary_keys[summary_range>0.0],
                summary_range[summary_range>0.0],
                summary_aoh[summary_range>0.0]
                )),
                columns = ['sid', 'range', 'aoh']
            ).to_csv(
                f'{output}.part',
                mode        = 'a',
                header      = False,
                index       = False#,
                #compression = 'gzip'
                )
        #os.rename(f'{output}.part', output)
        
        # Compress the file
        if output.endswith('.csv.gz'):
            with open(f'{output}.part', 'rb') as file_in:
                with gzip.open(output, 'wb') as file_out:
                    shutil.copyfileobj(file_in, file_out)
            os.remove(f'{output}.part')
        else:
            os.rename(f'{output}.part', output)



        if return_sum:
            output_sum += numpy.sum(summary_aoh[summary_aoh>0.0])
            return output_sum
        else:
            return output


def summarise_model(output, model, sid, area = None, return_sum=False):
    ...
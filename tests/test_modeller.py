import aoh
import os
from pathlib import Path

# Old tests for non-dynamic modeller.
#
# The new modeller can take an arbitrary number of layers as inputs.
# Tests need to be adapted.
#
#def test_modeller_dummy():
#    try:
#        aoh.modeller(
#            path     = 'tests/data/output_0.tif',
#            landc    = 'tests/data/landcover_0.tif',
#            dem      = 'tests/data/dem_0.tif',
#            maskRast = 'tests/data/mask_0.tif',
#            habs  = (0),
#            dems  = (0, 0)
#            )
#        os.remove('tests/data/output_0.tif')
#    except Exception as e:
#        assert False, f"'test_modeller_dummy' raised an exception {e}"
#
#
#def test_modeller_x10():
#    assert aoh.modeller(
#        path     = 'tests/data/output_x10.tif',
#        landc    = 'tests/data/landcover_tile_x10.tif',
#        dem      = 'tests/data/dem_tile_x10.tif',
#        maskRast = 'tests/data/mask_tile_x10.tif',
#        area     = 'tests/data/area_tile_x10.tif',
#        habs  = (1,2,3,4,5,6,7,8,9,10),
#        dems  = (250, 750),
#        return_sum = True
#        ) == 161
#    os.remove('tests/data/output_x10.tif')



from pathlib import Path

area_0             = Path(__file__).parent / "data" / "area_0.tif"
area_tile_x10      = Path(__file__).parent / "data" / "area_tile_x10.tif"
dem_0              = Path(__file__).parent / "data" / "dem_0.tif"
dem_tile_x10       = Path(__file__).parent / "data" / "dem_tile_x10.tif"
landcover_0        = Path(__file__).parent / "data" / "landcover_0.tif"
landcover_tile_x10 = Path(__file__).parent / "data" / "landcover_tile_x10.tif"
mask_0             = Path(__file__).parent / "data" / "mask_0.tif"
mask_tile_x10      = Path(__file__).parent / "data" / "mask_tile_x10.tif"
sid_tile_x10       = Path(__file__).parent / "data" / "sid_tile_x10.tif"


def test_modeller_dummy():
    
    template_layer = aoh.RasterLayer(
                name = 'template',
                path = str(landcover_0.resolve()),
                treatment = 'template'
                )
    
    # get model layers
    model_layers = [
        aoh.RasterLayer(
            name      = 'landcover',
            path      = str(landcover_0.resolve()),
            treatment = 'discrete',
            values    = [0],
            allow_empty_discrete = False
            ),
        aoh.RasterLayer(
            name      = 'elevation',
            path      = str(dem_0.resolve()),
            treatment = 'interval',
            values    = [0,0]
            ),
        aoh.RasterLayer(
            name      = 'mask',
            path      = str(mask_0.resolve()),
            treatment = 'mask'
            )
        ]

    # define output and parameters
    output_file = Path(__file__).parent / "data" / "output_0.tif"

    model_parameters = aoh.ModelParameters(
        output   = str(output_file.resolve()),
        additional_metadata = {'test_version':'dummy_output'},
        template = template_layer,
        layers   = model_layers,
        sid      = None
        )
    
    # cleanup, run
    if output_file.exists():
        output_file.unlink()
    aoh.modeller(model_parameters = model_parameters)

    # cleanup, return
    if output_file.exists():
        output_file.unlink()
        assert True
    else:
        assert False


def test_modeller_x10():
    
    template_layer = aoh.RasterLayer(
                name = 'template',
                path = str(landcover_tile_x10.resolve()),
                treatment = 'template'
                )
    
    # get model layers
    model_layers = [
        aoh.RasterLayer(
            name      = 'landcover',
            path      = str(landcover_tile_x10.resolve()),
            treatment = 'discrete',
            values    = [1,2,3,4,5,6,7,8,9,10],
            allow_empty_discrete = False
            ),
        aoh.RasterLayer(
            name      = 'elevation',
            path      = str(dem_tile_x10.resolve()),
            treatment = 'interval',
            values    = [250, 750]
            ),
        aoh.RasterLayer(
            name      = 'mask',
            path      = str(mask_tile_x10.resolve()),
            treatment = 'mask'
            ),
        aoh.RasterLayer(
            name      = 'area',
            path      = str(area_tile_x10.resolve()),
            treatment = 'weight'
        )
        ]

    # define output and parameters
    output_file = Path(__file__).parent / "data" / "output_x10.tif"

    model_parameters = aoh.ModelParameters(
        output   = str(output_file.resolve()),
        additional_metadata = {'test_version':'x10_output'},
        template = template_layer,
        layers   = model_layers,
        sid      = None
        )
    
    # cleanup, run
    if output_file.exists():
        output_file.unlink()
    assert aoh.modeller(model_parameters = model_parameters, return_sum = True) == 161

    # cleanup, return
    if output_file.exists():
        output_file.unlink()
        assert True
    else:
        assert False


if __name__ == '__main__':
    test_modeller_dummy()
    test_modeller_x10()
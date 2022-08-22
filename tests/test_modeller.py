import aoh

def test_modeller_dummy():
    try:
        aoh.modeller(
            path     = 'tests/data/output.tif',
            landc    = 'tests/data/landcover_0.tif',
            dem      = 'tests/data/dem_0.tif',
            maskRast = 'tests/data/mask_0.tif',
            habs  = (0),
            dems  = (0, 0)
            )
    except Exception as e:
        assert False, f"'test_modeller' raised an exception {e}"


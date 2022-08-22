### TEST ###

import aoh
import iucn_modlib_dev as iucn_modlib
from time import time


#token = open('/home/daniele_baisero/tokens/iucn_api.key', 'r').read()
token = open('/home/daniele_baisero/tokens/iucn_api.key', 'r').read()


taxon = iucn_modlib.TaxonFactoryRedListAPI('gorilla beringei', token)
start = time()
aoh.lib.mod.saveModel(
    landc = 'esacci_2020.tif',
    dem   = 'esacci_dem.tif',
    area  = 'esacci_area.tif',
    mask  = 'mask.gorilla_beringei.tif',
    habs  = iucn_modlib.translator.toESACCI(taxon.habitatCodes()),
    dems  = (taxon.elevation_lower, taxon.elevation_upper),
    path  = 'model.gorilla_beringei.tif'
    )
print(f'Processing time: {time()-start} seconds')


import cProfile
cProfile.run("""
saveModel(
    landc = 'esacci_2020.tif',
    dem   = 'esacci_dem.tif',
    area  = 'esacci_area.tif',
    mask  = 'mask.gorilla_beringei.tif',
    habs  = iucn_modlib.translator.toESACCI(taxon.habitatCodes()),
    dems  = (taxon.elevation_lower, taxon.elevation_upper),
    path  = 'model.gorilla_beringei.tif'
    )
    """)


import iucn_modlib_dev as iucn_modlib
import aoh
from aoh import apps
apps.serialModeller4KBA(
    species = 'Calonectris edwardsii',
    path = 'outputs',
    landc = 'esacci_2020.tif',
    dem = 'esacci_dem.tif',
    mask = 'KBAranges_2021-3.gpkg',
    token = '2849be0a0cbd990f5baacdc41f81a3b51e2e9bca67cabec6f722cbe6db8364d0',
    area = None)


import iucn_modlib_dev as iucn_modlib
import aoh
from aoh import apps
species = 22736173
aoh.serialModeller4KBA(
    species = species,
    path = 'outputs',
    landc = 'esacci_2020.tif',
    dem = 'esacci_dem.tif',
    mask = 'KBAranges_2021-3.gpkg',
    token = '2849be0a0cbd990f5baacdc41f81a3b51e2e9bca67cabec6f722cbe6db8364d0',
    area = None,
    sid = None,
    filename = f'{species} bin-model')
aoh.serialModeller4KBA(
    species = species,
    path = 'outputs',
    landc = 'esacci_2020.tif',
    dem = 'esacci_dem.tif',
    mask = 'KBAranges_2021-3.gpkg',
    token = '2849be0a0cbd990f5baacdc41f81a3b51e2e9bca67cabec6f722cbe6db8364d0',
    area = 'esacci_area.tif',
    sid = None,
    filename = f'{species} area-model')
aoh.serialModeller4KBA(
    species = species,
    path = 'outputs',
    landc = 'esacci_2020.tif',
    dem = 'esacci_dem.tif',
    mask = 'KBAranges_2021-3.gpkg',
    token = '2849be0a0cbd990f5baacdc41f81a3b51e2e9bca67cabec6f722cbe6db8364d0',
    area = 'esacci_area.tif',
    sid = 'esacci_sf7id.tif',
    filename = f'{species} summary')


from osgeo import ogr
src = ogr.Open('IBAT_2021_3_poly.gpkg',0)
lyr = src.GetLayer()

f = lyr.GetNextFeature()
g = f.geometry()
g.GetGeometryName()

f = lyr.GetNextFeature()
f.GetField('binomial')
f.geometry().GetGeometryName()
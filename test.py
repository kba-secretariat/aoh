### TEST ###

import aoh
import iucn_modlib
from time import time

#token = open('/home/daniele_baisero/tokens/iucn_api.key', 'r').read()
token = open('/home/redlist/tokens/iucn_api.key', 'r').read()

taxon = iucn_modlib.TaxonFactory('gorilla beringei', token)
taxon.fix('elevation')
taxon.fix('suitabilities')
taxon.fix('unmappable', unmapList='esa_cci')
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


taxon = iucn_modlib.TaxonFactory('balaenoptera musculus', token)
taxon.fix('elevation')
taxon.fix('suitabilities')
taxon.fix('unmappable', unmapList='esa_cci')
start = time()
aoh.lib.mod.saveModel(
    landc = 'esacci_2020.tif',
    dem   = 'esacci_dem.tif',
    area  = 'esacci_area.tif',
    mask  = 'mask.balaenoptera_musculus.tif',
    habs  = iucn_modlib.translator.toESACCI(taxon.habitatCodes()),
    dems  = (taxon.elevation_lower, taxon.elevation_upper),
    path  = 'model.balaenoptera_musculus.tif'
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

import aoh
aoh.serialModeller4KBA(
    species = 'Calonectris edwardsii',
    path = '/media/redlist/Extreme_APDB/ESACCI/outputs',
    landc = 'esacci_2020.tif',
    dem = 'esacci_dem.tif',
    mask = 'KBAranges_2021-3.gpkg',
    token = '2849be0a0cbd990f5baacdc41f81a3b51e2e9bca67cabec6f722cbe6db8364d0',
    area = None)
aoh.serialModeller4KBA(
    species = 'Gorilla beringei',
    path = '/media/redlist/Extreme_APDB/ESACCI/outputs',
    landc = 'esacci_2020.tif',
    dem = 'esacci_dem.tif',
    mask = 'KBAranges_2021-3.gpkg',
    token = '2849be0a0cbd990f5baacdc41f81a3b51e2e9bca67cabec6f722cbe6db8364d0',
    area = None)


from osgeo import ogr
src = ogr.Open('IBAT_2021_3_poly.gpkg',0)
lyr = src.GetLayer()

f = lyr.GetNextFeature()
g = f.geometry()
g.GetGeometryName()

f = lyr.GetNextFeature()
f.GetField('binomial')
f.geometry().GetGeometryName()
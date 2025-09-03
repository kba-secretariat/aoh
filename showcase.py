
import aoh
import os
token = os.getenv("REDLIST_API_TOKEN")

mask_ranges_factory = aoh.factories.KbaModelFactory(
    token         = token,
    iucn_ranges   = None,
    kba_ranges    = '/home/daniele_baisero/data/iucn/2025.1/IUCN_RL_2025_1_Species_Data_KBAranges.gpkg',
    template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    habitat_map   = None,
    translator    = None,
    elevation_map = None,
    area_layer    = None,
    sid_layer     = None,
    output_folder      = '/home/daniele_baisero/tmp/aoh_modeller_test',
    output_name_prefix = 'mask',
    output_name_by     = 'scientific_name',
    file_exists_behaviour = 'error'
    )

bin_ranges_factory = aoh.factories.KbaModelFactory(
    token         = token,
    iucn_ranges   = None,
    kba_ranges    = '/home/daniele_baisero/data/iucn/2025.1/IUCN_RL_2025_1_Species_Data_KBAranges.gpkg',
    template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    translator    = aoh.translators.toESACCI,
    elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
    area_layer    = None,
    sid_layer     = None,
    output_folder      = '/home/daniele_baisero/tmp/aoh_modeller_test',
    output_name_prefix = 'bin',
    output_name_by     = 'scientific_name',
    file_exists_behaviour = 'error'
    )

area_ranges_factory = aoh.factories.KbaModelFactory(
    token         = token,
    iucn_ranges   = None,
    kba_ranges    = '/home/daniele_baisero/data/iucn/2025.1/IUCN_RL_2025_1_Species_Data_KBAranges.gpkg',
    template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    translator    = aoh.translators.toESACCI,
    elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
    area_layer    = '/home/daniele_baisero/data/esacci/esacci_area.tif',
    sid_layer     = None,
    output_folder      = '/home/daniele_baisero/tmp/aoh_modeller_test',
    output_name_prefix = 'area',
    output_name_by     = 'scientific_name',
    file_exists_behaviour = 'error'
    )

sid_ranges_factory = aoh.factories.KbaModelFactory(
    token         = token,
    iucn_ranges   = None,
    kba_ranges    = '/home/daniele_baisero/data/iucn/2025.1/IUCN_RL_2025_1_Species_Data_KBAranges.gpkg',
    template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    translator    = aoh.translators.toESACCI,
    elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
    area_layer    = '/home/daniele_baisero/data/esacci/esacci_area.tif',
    sid_layer     = '/home/daniele_baisero/data/esacci/esacci_sf7id.tif',
    output_folder      = '/home/daniele_baisero/tmp/aoh_modeller_test',
    output_name_prefix = 'sid',
    output_name_by     = 'scientific_name',
    file_exists_behaviour = 'error'
    )


# Here we are running 4 different output types based on the KBA model factory options.

# Just the mask; The range of the species, rasterised along the template.
mask_ranges_factory.run_species_by_taxon_id(taxid = 39994)

# A binary habitat model (AOH), where each pixel is suitable (1) or unsuitable (0).
bin_ranges_factory.run_species_by_taxon_id(taxid = 39994)

# An area oh habitat model (AOH), where each suitable pixel is encoded with
# its area in km², and unsuitable ones are encoded with 0. Add the pixel values
# to get the model's total or partial surface to obtain its total or partial
# suitable AOH in km².
area_ranges_factory.run_species_by_taxon_id(taxid = 39994)

# This is a table, mostly for use by the KBA Secretariat.
# The SID input layer is a raster with pixels representing discrete
# contiguous areas; effectively a rasterised cell layer. For each unique
# cell id (as encoded in the SID layer pixel values), the output will contain
# the species ID, and the amount of species range and AOH in each cell.
sid_ranges_factory.run_species_by_taxon_id(taxid = 39994)

# The models can be called by taxon id (above), assessment id, scientific name,
# or from an assessment json as returned by the Red List V4 API (all below).
#mask_ranges_factory.run_species_by_assessment_id(assid = 115576640)
#mask_ranges_factory.run_species_by_scientific_name(scientific_name = 'Gorilla beringei')
#mask_ranges_factory.run_species_by_json(json = my_gorilla_assessment_json)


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
    output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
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
    output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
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
    output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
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
    output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
    output_name_prefix = 'sid',
    output_name_by     = 'scientific_name',
    file_exists_behaviour = 'error'
    )



mask_ranges_factory.run_species_by_taxon_id(taxid = 39994)
bin_ranges_factory.run_species_by_taxon_id(taxid = 39994)
area_ranges_factory.run_species_by_taxon_id(taxid = 39994)
sid_ranges_factory.run_species_by_taxon_id(taxid = 39994)


#area_factory.run_model_by_scientific_name(scientific_name = 'Gorilla beringei')
#area_factory.run_model_by_scientific_name(scientific_name = 'Pithecophaga jefferyi') # invalid geometry
#area_factory.run_model_by_scientific_name(scientific_name = 'Laniarius mufumbiri') # no habitats?
#area_factory.run_model_by_scientific_name(scientific_name = 'Balaeniceps rex') # invalid geometry


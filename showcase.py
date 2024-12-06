if True:
    import aoh
    import aoh_apps
    import os
    token = os.getenv("REDLIST_API_TOKEN")

    mask_factory = aoh_apps.kba_model_factory(
        token         = token,
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = None,
        translator    = None,
        elevation_map = None,
        area_layer    = None,
        sid_layer     = None,
        output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
        output_name_prefix = 'mask',
        output_name_by     = 'scientific_name',
        overwrite     = False
        )

    bin_factory = aoh_apps.kba_model_factory(
        token         = token,
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        translator    = aoh.translators.toESACCI,
        elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
        area_layer    = None,
        sid_layer     = None,
        output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
        output_name_prefix = 'bin',
        output_name_by     = 'scientific_name',
        overwrite     = False
        )

    area_factory = aoh_apps.kba_model_factory(
        token         = token,
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        translator    = aoh.translators.toESACCI,
        elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
        area_layer    = '/home/daniele_baisero/data/esacci/esacci_area.tif',
        sid_layer     = None,
        output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
        output_name_prefix = 'area',
        output_name_by     = 'scientific_name',
        overwrite     = False
        )

    sid_factory = aoh_apps.kba_model_factory(
        token         = token,
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        translator    = aoh.translators.toESACCI,
        elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
        area_layer    = '/home/daniele_baisero/data/esacci/esacci_area.tif',
        sid_layer     = '/home/daniele_baisero/data/esacci/esacci_sf7id.tif',
        output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
        output_name_prefix = 'sid',
        output_name_by     = 'scientific_name',
        overwrite     = False
        )

    mask_ranges_factory = aoh_apps.kba_model_factory(
        token         = token,
        ranges        = '/home/daniele_baisero/data/iucn/2024.1/IUCN_RL_2024_1_Species_Data.gpkg',
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = None,
        translator    = None,
        elevation_map = None,
        area_layer    = None,
        sid_layer     = None,
        output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
        output_name_prefix = 'mask',
        output_name_by     = 'scientific_name',
        overwrite     = False
        )

    bin_ranges_factory = aoh_apps.kba_model_factory(
        token         = token,
        ranges        = '/home/daniele_baisero/data/iucn/2024.1/IUCN_RL_2024_1_Species_Data.gpkg',
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        translator    = aoh.translators.toESACCI,
        elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
        area_layer    = None,
        sid_layer     = None,
        output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
        output_name_prefix = 'bin',
        output_name_by     = 'scientific_name',
        overwrite     = False
        )

    area_ranges_factory = aoh_apps.kba_model_factory(
        token         = token,
        ranges        = '/home/daniele_baisero/data/iucn/2024.1/IUCN_RL_2024_1_Species_Data.gpkg',
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        translator    = aoh.translators.toESACCI,
        elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
        area_layer    = '/home/daniele_baisero/data/esacci/esacci_area.tif',
        sid_layer     = None,
        output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
        output_name_prefix = 'area',
        output_name_by     = 'scientific_name',
        overwrite     = False
        )

    sid_ranges_factory = aoh_apps.kba_model_factory(
        token         = token,
        ranges        = '/home/daniele_baisero/data/iucn/2024.1/IUCN_RL_2024_1_Species_Data.gpkg',
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        translator    = aoh.translators.toESACCI,
        elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
        area_layer    = '/home/daniele_baisero/data/esacci/esacci_area.tif',
        sid_layer     = '/home/daniele_baisero/data/esacci/esacci_sf7id.tif',
        output_folder      = '/home/daniele_baisero/tmp/api_modeller_test',
        output_name_prefix = 'sid',
        output_name_by     = 'scientific_name',
        overwrite     = False
        )



#mask_factory.run_model_by_taxon_id(taxid = 39994)
#bin_factory.run_model_by_taxon_id(taxid = 39994)
#area_factory.run_model_by_taxon_id(taxid = 39994)
#sid_factory.run_model_by_taxon_id(taxid = 39994)

mask_ranges_factory.run_model_by_taxon_id(taxid = 39994)
bin_ranges_factory.run_model_by_taxon_id(taxid = 39994)
area_ranges_factory.run_model_by_taxon_id(taxid = 39994)
sid_ranges_factory.run_model_by_taxon_id(taxid = 39994)


#area_factory.run_model_by_scientific_name(scientific_name = 'Gorilla beringei')
#area_factory.run_model_by_scientific_name(scientific_name = 'Pithecophaga jefferyi') # invalid geometry
#area_factory.run_model_by_scientific_name(scientific_name = 'Laniarius mufumbiri') # no habitats?
#area_factory.run_model_by_scientific_name(scientific_name = 'Balaeniceps rex') # invalid geometry


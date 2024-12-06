import aoh
from aoh import aoh_apps
import os
from osgeo import ogr
from tqdm import tqdm
import ray
import random

if __name__ == "__main__":

    token = os.getenv("REDLIST_API_TOKEN")

    threads = 1

    sid_ranges_factory = aoh_apps.kba_model_factory(
        token         = token,
        ranges        = '/home/daniele_baisero/data/iucn/2024.2/IUCN_RL_2024_2_Species_Data.gpkg',
        template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
        translator    = aoh.translators.toESACCI,
        elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
        area_layer    = '/home/daniele_baisero/data/esacci/esacci_area.tif',
        sid_layer     = '/home/daniele_baisero/data/esacci/esacci_sf7id.tif',
        output_folder      = '/home/daniele_baisero/apdb_2024_2/sid',
        output_name_prefix = 'sid',
        output_name_by     = 'assid',
        file_exists_behaviour = 'skip'
        )

    # get all taxids
    teas = ['oolong', 'rose tea', 'cardamom tea', 'chamomile', 'chai', 'earl grey', 'green tea', 'jasmine tea', 'matcha']
    print('Retrieving list of species.')
    print(f'...this may take some time; have a cup of relaxing tea. I suggest {random.choice(teas)}.')
    ranges = ogr.Open(sid_ranges_factory.ranges, 0)
    layer  = ranges.GetLayer()
    taxids = {feature.GetField('id_no') for feature in layer}
    ranges = None
    print(f"...ok, that's out of the way. I have found {len(taxids)} specie, by the way.")

    if threads == 1:
        print("Processing spatial summaries.")
        for taxid in tqdm(taxids):
            try:
                sid_ranges_factory.run_model_by_taxon_id(taxid = taxid)
            except Exception as e:
                print(f'Error processing sid for taxid {taxid}.')
                raise e

    elif threads > 1:
        # instantiate ray
        print('starting ray')
        if threads > os.cpu_count():
            print(f'Requested more threads than available ({threads} vs {os.cpu_count()}).',
                  f'Falling back to {os.cpu_count()}')
            threads = os.cpu_count()
        ray.init(num_cpus = threads)

        # parallelise the method
        @ray.remote
        def parallel_model(factory, taxid):
            return factory.run_model_by_taxon_id(taxid)

        # run the methods and count completed
        print(f'Compiling parallel processes.')
        futures = [parallel_model.remote(sid_ranges_factory, t) for t in taxids]        
        print(f'Counting completed processes')
        with tqdm(total=len(futures)) as progressbar:
            while futures:
                _, futures = ray.wait(futures)
                progressbar.update(1)

    else:
        raise ValueError('"threads" must be a positive integer.')

# HIC SVNT DRACONES

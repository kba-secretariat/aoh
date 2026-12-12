import aoh
import os
import re
from osgeo import ogr
from pathlib import Path
from tqdm import tqdm
from multiprocessing import Pool, cpu_count
import random
from functools import partial


def get_taxids(ranges_file):
    ranges = ogr.Open(ranges_file, 0)
    if ranges is None:
        raise RuntimeError(f"Could not open {ranges_file}")
    try:
        layer = ranges.GetLayer()
        return {feature.GetField('sis_taxon_id') for feature in layer}
    finally:
        ranges = None


def main(token, threads=1, assessments_path = None):

    if not isinstance(threads, int) or threads <= 0:
        raise ValueError('"threads" must be a positive integer.')

    if threads > 1 and assessments_path is None:
        raise ValueError(f"Parallel processing is only possible with predownloaded jsons in assessments_path")

    hm_factory = aoh.factories.KbaModelFactory(
        token         = token,
        kba_ranges    = str(Path.home() / 'data' / 'iucn' / '2026.1' / 'redlist_2026-1_KBAranges_qgis.gpkg'),    
        template      = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        habitat_map   = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        translator    = aoh.translators.toESACCI,
        elevation_map = str(Path.home() / 'data' / 'esacci' / 'esacci_dem.tif'),
        area_layer    = None,
        sid_layer     = None,
        output_folder      = str(Path.home() / 'apdb' / 'apdb_2026_1' / 'hm'),
        previous_output_folder = str(Path.home() / 'apdb' / 'apdb_2024_2' / 'hm'),
        output_name_prefix = 'hm',
        output_name_by = ['scientific_name','taxid','assid'],
        file_exists_behaviour = 'skip'
        )

    sid_factory = aoh.factories.KbaModelFactory(
        token         = token,
        kba_ranges    = str(Path.home() / 'data' / 'iucn' / '2026.1' / 'redlist_2026-1_KBAranges_qgis.gpkg'),
        template      = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        habitat_map   = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        translator    = aoh.translators.toESACCI,
        elevation_map = str(Path.home() / 'data' / 'esacci' / 'esacci_dem.tif'),
        area_layer    = str(Path.home() / 'data' / 'esacci' / 'esacci_area.tif'),
        sid_layer     = str(Path.home() / 'data' / 'esacci' / 'esacci_sf7id.tif'),
        output_folder      = str(Path.home() / 'apdb' / 'apdb_2026_1' / 'sid'),
        previous_output_folder = str(Path.home() / 'apdb' / 'apdb_2024_2' / 'sid'),
        output_name_prefix = 'sid',
        output_name_by = ['scientific_name','taxid','assid'],
        file_exists_behaviour = 'skip'
        )

    sid_h3_factory = aoh.factories.KbaModelFactory(
        token         = token,
        kba_ranges    = str(Path.home() / 'data' / 'iucn' / '2026.1' / 'redlist_2026-1_KBAranges_qgis.gpkg'),
        template      = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        habitat_map   = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        translator    = aoh.translators.toESACCI,
        elevation_map = str(Path.home() / 'data' / 'esacci' / 'esacci_dem.tif'),
        area_layer    = str(Path.home() / 'data' / 'esacci' / 'esacci_area.tif'),
        sid_layer     = str(Path.home() / 'data' / 'h3' / 'esacci_2020_h37.tif'),
        output_folder      = str(Path.home() / 'apdb' / 'apdb_2026_1' / 'sid_h3'),
        #previous_output_folder = str(Path.home() / 'apdb' / 'apdb_2024_2' / 'sid_h3'),
        output_name_prefix = 'sid',
        output_name_by = ['scientific_name','taxid','assid'],
        file_exists_behaviour = 'skip'
        )

    # get all taxids
    teas = ['oolong', 'rose tea', 'cardamom tea', 'chamomile', 'chai', 'earl grey', 'green tea', 'jasmine tea', 'matcha']
    print('Retrieving list of species.')
    print(f'...this may take some time; have a cup of relaxing tea. I suggest {random.choice(teas)}.')
    taxids = get_taxids(hm_factory.kba_ranges)
    print(f"...ok, that's out of the way. I have found {len(taxids)} species, by the way.")

    # define list of json file jobs if assessments are provided
    # used by both series and parallel processing
    if assessments_path:
        json_index = {}
        for path in list(Path(assessments_path).rglob("assessment__*.json")):
            taxid = re.search(r'(?:^|__)taxid=(\d+)(?=\.|__|$)', path.name).group(1)
            json_index[taxid] = str(path)
        json_files = [json_index[str(taxid)] for taxid in taxids] # raises if json is not found

    # series pipeline
    if threads == 1:

        print("Processing species in series.")
        for taxid in tqdm(taxids):
            try:
                if assessments_path:
                    hm_factory.run_species_by_json(json = json_index[taxid])
                    sid_factory.run_species_by_json(json = json_index[taxid])
                    sid_h3_factory.run_species_by_json(json = json_index[taxid])
                else:
                    hm_factory.run_species_by_taxon_id(taxid = taxid)
                    sid_factory.run_species_by_taxon_id(taxid = taxid)
                    sid_h3_factory.run_species_by_taxon_id(taxid = taxid)
            except Exception as e:
                print(f'Error processing hm for taxid {taxid}.')
                raise e

    # parallel pipeline
    elif threads > 1:

        if threads > cpu_count():
            print(f'Requested more threads than available ({threads} vs {cpu_count()}).',
                  f'Falling back to {cpu_count()}')
            threads = cpu_count()

        print(f'Processing species in parallel.')
        with Pool(processes=threads) as pool:
            worker = partial(parallel_worker, factories = (hm_factory, sid_factory, sid_h3_factory))
            for _ in tqdm(pool.imap_unordered(worker, json_files), total=len(json_files), desc='taxids'):
                    pass

    # unreachable-state check
    else:
        raise RuntimeError(f"Unexpected value for threads: {threads}")


# parallel worker defined at module level to allow pickling
def parallel_worker(assessment_json, factories):
    for factory in factories:
        factory.run_species_by_json(json = assessment_json)


if __name__ == "__main__":

    token = os.getenv("REDLIST_API_TOKEN")
    threads = 10
    #assessments_path = input("Enter path to JSON assessments (press Enter for None): ").strip() or None
    assessments_path = '/home/daniele_baisero/apdb/apdb_2026_1/assessments'

    if assessments_path is not None and not Path(assessments_path).exists():
        raise FileNotFoundError(f"Path does not exist: {assessments_path}")

    main(token = token, threads = threads, assessments_path = assessments_path)

# HIC SVNT DRACONES
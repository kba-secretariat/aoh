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


def main(token, output_path, previous_path = None, threads=1):

    if not isinstance(threads, int) or threads <= 0:
        raise ValueError('"threads" must be a positive integer.')

    if threads > 1 and not (output_path / "assessments").is_dir():
        raise ValueError(f"Parallel processing is only possible with predownloaded jsons in assessments_path")

    output_path = Path.home() / 'apdb' / 'apdb_2026_1'
    if not output_path.exists():
        raise FileNotFoundError(f"Output path does not exist: {str(output_path)}")

    previous_path = Path.home() / 'apdb' / 'apdb_2024_2'
    if previous_path is not None and not previous_path.exists():
        raise FileNotFoundError(f"Previous path does not exist: {str(previous_path)}")

    (output_path / 'hm').mkdir(exist_ok=True)
    hm_factory = aoh.factories.KbaModelFactory(
        token         = token,
        kba_ranges    = str(Path.home() / 'data' / 'iucn' / '2026.1' / 'redlist_2026-1_KBAranges_qgis.gpkg'),    
        template      = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        habitat_map   = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        translator    = aoh.translators.toESACCI,
        elevation_map = str(Path.home() / 'data' / 'esacci' / 'esacci_dem.tif'),
        area_layer    = None,
        sid_layer     = None,
        output_folder = str(output_path / 'hm'),
        previous_output_folder = str(previous_path / 'hm') if previous_path is not None else None,
        output_name_prefix = 'hm',
        output_name_by = ['scientific_name','taxid','assid'],
        file_exists_behaviour = 'skip'
        )

    (output_path / 'sid').mkdir(exist_ok=True)
    sid_factory = aoh.factories.KbaModelFactory(
        token         = token,
        kba_ranges    = str(Path.home() / 'data' / 'iucn' / '2026.1' / 'redlist_2026-1_KBAranges_qgis.gpkg'),
        template      = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        habitat_map   = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        translator    = aoh.translators.toESACCI,
        elevation_map = str(Path.home() / 'data' / 'esacci' / 'esacci_dem.tif'),
        area_layer    = str(Path.home() / 'data' / 'esacci' / 'esacci_area.tif'),
        sid_layer     = str(Path.home() / 'data' / 'esacci' / 'esacci_sf7id.tif'),
        output_folder = str(output_path / 'sid'),
        previous_output_folder = str(previous_path / 'sid') if previous_path is not None else None,
        output_name_prefix = 'sid',
        output_name_by = ['scientific_name','taxid','assid'],
        file_exists_behaviour = 'skip'
        )

    (output_path / 'sid_h3').mkdir(exist_ok=True)        
    sid_h3_factory = aoh.factories.KbaModelFactory(
        token         = token,
        kba_ranges    = str(Path.home() / 'data' / 'iucn' / '2026.1' / 'redlist_2026-1_KBAranges_qgis.gpkg'),
        template      = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        habitat_map   = str(Path.home() / 'data' / 'esacci' / 'esacci_2022.tif'),
        translator    = aoh.translators.toESACCI,
        elevation_map = str(Path.home() / 'data' / 'esacci' / 'esacci_dem.tif'),
        area_layer    = str(Path.home() / 'data' / 'esacci' / 'esacci_area.tif'),
        sid_layer     = str(Path.home() / 'data' / 'h3' / 'esacci_2020_h37.tif'),
        output_folder = str(output_path / 'sid_h3'),
        #previous_output_folder = str(previous_path / 'sid_h3') if previous_path is not None else None,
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
    assessments_path = output_path / 'assessments'
    if assessments_path.exists():
        json_index = {}
        for path in list(assessments_path.rglob("assessment__*.json")):
            taxid = re.search(r'(?:^|__)taxid=(\d+)(?=\.|__|$)', path.name).group(1)
            json_index[taxid] = str(path)
        json_files = [json_index[str(taxid)] for taxid in taxids] # raises if json is not found

    # series pipeline
    if threads == 1:

        print("Processing species in series.")
        for taxid in tqdm(taxids):
            try:
                if assessments_path.exists():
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
    output_path = Path.home() / 'apdb' / 'apdb_2026_1'
    previous_path = Path.home() / 'apdb' / 'apdb_2024_2'

    main(token=token, output_path=output_path, previous_path=previous_path, threads=threads)

# HIC SVNT DRACONES
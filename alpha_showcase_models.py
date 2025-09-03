import aoh
import aoh_apps
import os
token = os.getenv("REDLIST_API_TOKEN")

import redlistapi
import time
import requests
import traceback
from tqdm import tqdm

def get_all(response, get, verbose=False):
    '''
    Get all items from a paged response
    '''

    if verbose:
        # Setup tqdm tracking
        total_pages = int(response.headers['Total-Pages'])
        progress_bar = tqdm(total=total_pages, desc="Retrieving", unit="pages")

    # If response is not first page, get response first page
    if response.headers['Current-Page'] != 1:
        if verbose:
            progress_bar.update(1)
        response = requests.get(response.links['first']['url'], headers=response.request.headers)
        response.raise_for_status()

    # Prepare output
    output = response.json()[get]

    # Get additional responses if available
    while 'next' in response.links:
        if verbose:
            progress_bar.update(1)
        response = requests.get(response.links['next']['url'], headers=response.request.headers)
        response.raise_for_status()
        output.extend(response.json()[get])

    # Close progress bar
    if verbose:
        progress_bar.close()

    # Return
    return output


def list_all_assessments(
        token:str,
        year_published:int=None, latest:bool=None, scope_code:int=None,
        get:str=None, verbose:bool=False
        ):
    api = redlistapi.V4_Interface(token=token)
    kingdoms = api.taxa.kingdom.list().json()
    kingdoms = kingdoms['kingdom_names']
    assessments = []
    for kingdom in kingdoms:
        if verbose:
            print(f'Getting list of assessments for Kingdom: {kingdom}')
        response = api.taxa.kingdom.by_kingdom_name(
            kingdom_name=kingdom, page=None,
            year_published=year_published, latest=latest, scope_code=scope_code,
            verbose=verbose)
        assessments.extend(get_all(response, 'assessments', verbose))
        
    return [a.get(get) for a in assessments] if get else assessments

assessments = list_all_assessments(token=token, verbose=True)
print(assessments)

#api = redlistapi.V4_Interface(token=token)
#api.taxa.kingdom.by_kingdom_name(kingdom_name='ANIMALIA').json().keys()
api = redlistapi.V4_Interface(token=token)

api.assessment.by_assessment_id(assessment_id=495994).json().get('taxon').get('species')

assessment_factory = redlistapi.AssessmentFactory(token=token)

bin_factory = aoh_apps.kba_model_factory(
    token         = token,
    template      = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    habitat_map   = '/home/daniele_baisero/data/esacci/esacci_2020.tif',
    translator    = aoh.translators.toESACCI,
    elevation_map = '/home/daniele_baisero/data/esacci/esacci_dem.tif',
    area_layer    = None,
    sid_layer     = None,
    output_folder      = '/home/daniele_baisero/2024-1_models/models',
    output_name_prefix = 'bin',
    output_name_by     = 'scientific_name',
    overwrite     = False
    )

def model_assid(assid):
    assessment = assessment_factory.from_assessment_id(assid)
    is_species = assessment.assessment.get('taxon').get('species')
    has_ranges = assessment.assessment.get('assessment_ranges')
    if is_species and has_ranges:
        print(assessment.assid, 'true')
        bin_factory.run_model_by_assessment_id(assid=assid)
    else:
        print(assessment.assid, 'false')

for assid in [assessment['assessment_id'] for assessment in assessments]:
    time.sleep(1)
    try:
        model_assid(assid)
    except Exception as e:
        log_path = f'/home/daniele_baisero/2024-1_models/models/error_{assid}.log'
        with open(log_path, 'w') as file:
            file.write(traceback.format_exc())
import aoh
import os
from pathlib import Path
import shutil
import traceback
from time import sleep

from   datetime import datetime
import redlistapi
import geojson
from osgeo import ogr, gdal

# Setup GeoJSON max object size in MB (default = 200).
# From GDAL >= 3.5.2 value can be set to 0 for unlimited.
#gdal.SetConfigOption('OGR_GEOJSON_MAX_OBJ_SIZE', '5000')
os.environ["OGR_GEOJSON_MAX_OBJ_SIZE"] = "99999999"

class KbaModelFactory:
    def __init__(
            self,
            token,
            template,
            habitat_map,
            translator,
            elevation_map,
            output_folder,
            previous_output_folder = None,
            area_layer = None,
            sid_layer = None,
            output_name_prefix = None,
            output_name_by = ['scientific_name','taxid','assid'],
            file_exists_behaviour = 'error',
            iucn_ranges = None,
            kba_ranges = None
            ):
        self.token          = token
        self.iucn_ranges    = iucn_ranges
        self.kba_ranges     = kba_ranges
        self.template       = template
        self.habitat_map    = habitat_map
        self.translator     = translator
        self.elevation_map  = elevation_map
        self.area_layer     = area_layer
        self.sid_layer      = sid_layer
        self.output_folder  = output_folder
        self.previous_output_folder = previous_output_folder
        self.output_name_prefix = output_name_prefix
        self.output_name_by = output_name_by
        self.file_exists_behaviour = file_exists_behaviour
        self.setup()

    def setup(self):
        # setup and modify assessment_factory if needed
        self.assessment_factory = redlistapi.AssessmentFactory
        self.assessment_factory = self.assessment_factory(token=self.token)

        # test iucn_ranges structure
        if self.iucn_ranges:
            source = ogr.Open(self.iucn_ranges, 0)
            layer = source.GetLayer()            
            layer_defn = layer.GetLayerDefn()
            layer_fields = [
                layer_defn.GetFieldDefn(i).GetName()
                for i in range(layer_defn.GetFieldCount())
                ]
            source, layer = None, None
            required_fields = ['sis_taxon_id', 'presence', 'origin', 'seasonal'] 
            if not all([field in layer_fields for field in required_fields]):
                raise ValueError(f"iucn_ranges file does not contain required fields {required_fields}.")

        # test kba_ranges structure
        if self.kba_ranges:
            source = ogr.Open(self.kba_ranges, 0)
            layer = source.GetLayer()            
            layer_defn = layer.GetLayerDefn()
            layer_fields = [
                layer_defn.GetFieldDefn(i).GetName()
                for i in range(layer_defn.GetFieldCount())
                ]
            source, layer = None, None
            required_fields = ['sis_taxon_id', 'season'] 
            if not all([field in layer_fields for field in required_fields]):
                raise ValueError(f"kba_ranges file does not contain required fields {required_fields}.")


    def combine_seasons(self, seasons):
        '''Combine combinations of KBA seasons to functional seasons

        examples:
            {'breeding'}    -> {'breeding'}
            {'nonbreeding'} -> {'nonbreeding'}
            {'resident'}    -> {'resident'}
            {'breeding', 'nonbreeding'} -> {'breeding', 'nonbreeding'}
            {'breeding', 'resident'}    -> {'breeding', 'nonbreeding'}
            {'nonbreeding', 'resident'} -> {'breeding', 'nonbreeding'}
            {'breeding', 'nonbreeding', 'resident'} -> {'breeding', 'nonbreeding'}
        '''
        seasons = set(seasons)
        if seasons.difference({'breeding', 'nonbreeding', 'resident'}):
            raise ValueError('Unsupported values in seasons')
        if len(seasons) > 1:
            seasons = {'breeding', 'nonbreeding'}
        return seasons

    def get_ranges(self, assessment:redlistapi.Assessment):

        # case where kba_ranges input is provided
        if self.kba_ranges:
            source = ogr.Open(self.kba_ranges, 0)
            layer = source.GetLayer()
            layer.SetAttributeFilter(f"sis_taxon_id = {assessment.taxid}")
            ranges = geojson.FeatureCollection([                                #TODO: remove conversion to geojson
                geojson.loads(feature.ExportToJson())                           #    : and load layer as vector layer?
                for feature in layer
                ])
            source, layer = None, None # just in case house cleaning
            return ranges

        # case where iucn_ranges input is provided
        elif self.iucn_ranges:
            source = ogr.Open(self.iucn_ranges, 0)
            layer = source.GetLayer()
            layer.SetAttributeFilter(f"sis_tason_id = {assessment.taxid}")
            assessment.ranges = geojson.FeatureCollection([                     #TODO: remove conversion to geojson
                geojson.loads(feature.ExportToJson())                           #    : and load layer as vector layer?
                for feature in layer
                ])
            ranges = assessment.ranges_kba()
            source, layer = None, None # just in case house cleaning
            return ranges

        # case where input is not provided and API is used
        else:
            raise ValueError('Either a KBA_ranges file or an IUCN_ranges file must be provided.')
            if not assessment.ranges:
                assessment = spatial.spatialise_assessment(assessment, self.token)
            ranges = assessment.ranges_kba()

        # return
        return ranges

    def get_habitats(self, assessment:redlistapi.Assessment):
        habitats = assessment.assessment['habitats']
        habitats = aoh.fixers.habitat_fixer(habitats)
        return habitats
    
    def get_range_seasons(self, assessment:redlistapi.Assessment):
        # note: ranges are already kba-translated, so are seasons within them.
        ranges = self.get_ranges(assessment)
        seasons = {f['properties']['season'] for f in ranges['features']}
        seasons = self.combine_seasons(seasons)
        return seasons
    
    def get_habitat_seasons(self, assessment:redlistapi.Assessment):
        # setup empty seasons list
        seasons = set()
        
        # get habitats
        habitats = self.get_habitats(assessment)
        
        # only use translateable habitats
        # note: the translator takes in a list of IUCN habitat codes formatted
        # with dot-separation ('nn.nn.nn'), while the codes in the assessment
        # are coded with underscore-separation ('nn_nn_nn), so we transform them
        # on the fly for the translator.
        # the translator output will be a list of landcover values that the code
        # translates to, and if the list is empty it means that the code cannot
        # be used in a model with that specific landcover.
        if self.translator:
            habitats = [
                h for h in habitats
                if self.translator([h['code'].replace('_','.')])
                ]

        # only use suitable habitats
        habitats = [h for h in habitats if h['suitability'] in ('Suitable', 'Unknown')]

        # create empty season set
        seasons  = set()
        
        # add breeding season
        if any([h['season'] == 'Breeding Season' for h in habitats]):
            seasons.add('breeding')
        
        # add nonbreeding season
        if any([h['season'] == 'Non-Breeding Season' for h in habitats]):
            seasons.add('nonbreeding')
        
        # add resident season
        if any([h['season'] in ('Resident', 'Seasonal Occurrence Unknown') for h in habitats]):
            seasons.add('resident')
        
        # evaluate combinations
        seasons = self.combine_seasons(seasons)
        # return
        return seasons
    
    def get_model_seasons(self, assessment:redlistapi.Assessment):
        # get range and habitat seasons
        range_seasons = self.get_range_seasons(assessment)
        habitat_seasons = self.get_habitat_seasons(assessment)
        # if both are resident, return resident. Note: this is essential.
        if 'resident' in range_seasons and 'resident' in habitat_seasons:
            return {'resident'}
        # otherwise explode resident seasons so that we can discretely compare
        # which seasons have both teh range and habitat data needed for modeling
        if 'resident' in range_seasons:
            range_seasons = {'breeding', 'nonbreeding'}
        if 'resident' in habitat_seasons:
            habitat_seasons = {'breeding', 'nonbreeding'}
        # get the common seasons (breeding, nonbreeding)
        seasons = range_seasons.intersection(habitat_seasons)
        # Note: we don't need to combine the final seasons because we are
        # preemtively returning 'resident'. The preemtive return is essential.
        # finally return
        return seasons
    
    def get_seasonal_ranges(self, assessment:redlistapi.Assessment, season:str):
        # get ranges
        ranges = self.get_ranges(assessment)
        # filter ranges and convert to GeoJson
        features = [
            f for f in ranges['features']
            if f['properties']['season'] in (season, 'resident')
            ]
        ranges = geojson.FeatureCollection(features)
        # return
        return ranges
    
    def get_seasonal_habitats(self, assessment:redlistapi.Assessment, season:str):
        '''get a seasonal model habitats from the assessment'''

        # define season filter
        season_filter = {'Resident', 'Seasonal Occurrence Unknown'}
        if season == 'resident':
            pass # filter already defined, but kept for error catching
        elif season == 'breeding':
            season_filter.add('Breeding Season')
        elif season == 'nonbreeding':
            season_filter.add('Non-Breeding Season')
        else:
            raise ValueError(f"Invalid season {season}. Must be 'breeding', 'nonbreeding', or 'resident'.")

        # define suitability filter
        suitability_filter = {'Suitable', 'Unknown'}

        # get and filter habitats
        habitats = self.get_habitats(assessment)
        habitats = [
            h for h in habitats
            if  h['season']      in season_filter
            and h['suitability'] in suitability_filter
            ]

        # return
        return habitats 

    def get_seasonal_habitat_codes(self, assessment:redlistapi.Assessment, season:str):
        # get habitats
        habitats = self.get_seasonal_habitats(assessment, season)
        # get codes
        codes = [h['code'] for h in habitats]
        # translate and return
        if self.translator:
            codes = [code.replace('_', '.') for code in codes]
            return self.translator(codes)
        # return without translating
        return codes

    def get_elevations(self, assessment:redlistapi.Assessment):
        elevations = aoh.fixers.elevation_fixer(
            elevation_lower = assessment.assessment.get('supplementary_info',{}).get('lower_elevation_limit'),
            elevation_upper = assessment.assessment.get('supplementary_info',{}).get('upper_elevation_limit')
            )
        return elevations
    
    def get_model_metadata(self, assessment:redlistapi.Assessment, season:str):
        return {
            'assessment id'  : assessment.assid,
            'taxon id'       : assessment.taxid,
            'scientific name': assessment.scientific_name,
            'season'         : season,
            'model author'   : f"Daniele Baisero and KBA Secretariat ({datetime.now().year})",
            'model data'     : assessment.assessment.get('url')
            }

    def get_file_name(self, assessment:redlistapi.Assessment, season:str):
                # ensure output_name_by is a list
        if isinstance(self.output_name_by, str):
            self.output_name_by = [self.output_name_by]
        elif not isinstance(self.output_name_by, list):
            self.output_name_by = list(self.output_name_by)
        # get base name
        # use __ (dunder) as field separator
        # use = (assignment) as key-value delimiter
        # use _ (under) as space encoding within values
        file_name = '__'.join([
            f'{part}={str(getattr(assessment, part)).strip().replace(" ", "_")}'
            for part in self.output_name_by
            ])
        # add prefix and seasonal postfix
        # use __ (dunder) as field separator
        file_name = '__'.join(filter(None,(
            self.output_name_prefix, # prefix part
            file_name,               # name_by part
            f'season={season}'       # season part
            )))
        # add extension
        file_name = file_name + ('.csv.gz' if self.sid_layer else '.tif')
        # return
        return file_name


    def get_output_filepath(self, assessment:redlistapi.Assessment, season:str):
        # get file name
        file_name = self.get_file_name(assessment, season)
        # add path
        file_path = Path(self.output_folder) / file_name
        # return
        return file_path


    def get_previous_filepath(self, assessment:redlistapi.Assessment, season:str) -> Path | None:
        if not self.previous_output_folder:
            return None

        folder = Path(self.previous_output_folder)
        ext = self.get_output_filepath(assessment, season).suffix
        assid = str(assessment.assid)

        # Build the index only once per folder.
        cache = getattr(self, "_previous_files_by_assid_cache", None)
        folder_key = str(folder)

        if cache is None or cache[0] != folder_key:
            index: dict[str, list[str]] = {}
            marker = "__assid="

            with os.scandir(folder) as entries:
                for entry in entries:
                    name = entry.name
                    # Skips
                    if not name.endswith(ext) or not entry.is_file():
                        continue
                    # Remove the extension.
                    stem = name[:-len(ext)]
                    # Find the assid field.
                    pos = stem.find(marker)
                    if pos == -1:
                        continue
                    # Find the assid value
                    start = pos + len(marker)
                    end = stem.find("__", start)
                    assid = stem[start:] if end == -1 else stem[start:end]
                    # Append the filename
                    if assid:
                        index.setdefault(assid, []).append(name)

            cache = (folder_key, index)
            self._previous_files_by_assid_cache = cache

        season_marker = f"__season={season}"

        # Examine only filenames indexed under this assid.
        for name in cache[1].get(assid, ()):
            if not name.endswith(ext):
                continue

            # Require an exact season field, regardless of field order.
            if (
                f"{season_marker}__" not in name
                and not name.endswith(season_marker + ext)
            ):
                continue

            return folder / name

        return None


    ## TEMPORARY: delete after the 2026.1 run
    #def get_previous_filepath(self, assessment:redlistapi.Assessment, season:str) -> Path | None:
    #    if not self.previous_output_folder:
    #        return None
    #
    #    folder = Path(self.previous_output_folder)
    #    ext = self.get_output_filepath(assessment, season).suffix
    #    assid = str(assessment.assid)
    #
    #    # Build the index only once per folder.
    #    cache = getattr(self, "_previous_files_by_assid_cache", None)
    #    folder_key = str(folder)
    #
    #    if cache is None or cache[0] != folder_key:
    #        index: dict[str, list[str]] = {}
    #        marker = "_assid_"
    #
    #        with os.scandir(folder) as entries:
    #            for entry in entries:
    #                name = entry.name
    #                # Skips
    #                if not name.endswith(ext) or not entry.is_file():
    #                    continue
    #                # Remove the extension.
    #                stem = name[:-len(ext)]
    #                # Find the assid field.
    #                pos = stem.find(marker)
    #                if pos == -1:
    #                    continue
    #                # Find the assid value
    #                start = pos + len(marker)
    #                end = stem.find("_", start)
    #                assid = stem[start:] if end == -1 else stem[start:end]
    #                # Append the filename
    #                if assid:
    #                    index.setdefault(assid, []).append(name)
    #
    #        cache = (folder_key, index)
    #        self._previous_files_by_assid_cache = cache
    #
    #    # Examine only filenames indexed under this assid.
    #    for name in cache[1].get(assid, ()):
    #        if not name.endswith(ext):
    #            continue
    #
    #        # Require an exact season field, regardless of field order.
    #        if f"_{season}{ext}" not in name:
    #            continue
    #
    #        return folder / name
    #
    #    return None


    def file_exists_run_approval(self, assessment:redlistapi.Assessment, season:str):
        '''Manages file-exists behaviour
        
        Returns True if the model should be run, and False otherwise.
        Will raise errors in select cases
        '''
        # define paths
        output_path = self.get_output_filepath(assessment, season)
        output_path_err = Path(f"{output_path}.err")
        # manage behaviour in case the output file exists
        if output_path.exists() or output_path_err.exists():
            if self.file_exists_behaviour == 'skip':
                return False
            elif self.file_exists_behaviour == 'overwrite':
                output_path.unlink(missing_ok=True)
                output_path_err.unlink(missing_ok=True)
                return True
            elif self.file_exists_behaviour == 'error':
                raise ValueError({f"The file '{str(output_path)}' or '{str(output_path_err)}' already exists."})
            else:
                raise ValueError(
                    'Invalid parameter for "file_exists_behaviour".'
                    "supported values are 'error', 'overwrite' and 'skip'."
                    )
        else:
            return True


    def run_model(self, assessment:redlistapi.Assessment, season:str, range_fallback = False):
        
        # returns True if the summary should run, and False otherwise.
        # will also raise appropriate errors.
        # therefore if no approval, exit
        if not self.file_exists_run_approval(assessment, season):
            return
        
        # get output path and metadata
        output_path = self.get_output_filepath(assessment, season)
        output_path_err = Path(f"{output_path}.err")
        output_metadata = self.get_model_metadata(assessment, season)

        # copy from previous run
        previous_path = self.get_previous_filepath(assessment, season)
        if previous_path:
            #shutil.copy2(previous_path, output_path)
            tmp_path = output_path.with_name(previous_path.name + ".part")
            shutil.copy2(previous_path, tmp_path)
            tmp_path.replace(output_path)
            return

        # run
        try:
            # get template layer
            template_layer = aoh.RasterLayer(
                name = 'template',
                path = self.template,
                treatment = 'template'
                ) if self.template else None
            # get model layers
            model_layers = []
            if self.habitat_map:
                model_layers.append(aoh.RasterLayer(
                    name      = 'landcover',
                    path      = self.habitat_map,
                    treatment = 'discrete',
                    values    = self.get_seasonal_habitat_codes(assessment, season),
                    allow_empty_discrete = range_fallback
                    ))
            if self.elevation_map:
                model_layers.append(aoh.RasterLayer(
                    name      = 'elevation',
                    path      = self.elevation_map,
                    treatment = 'interval',
                    values    = self.get_elevations(assessment)
                    ))                
            if self.area_layer:
                model_layers.append(aoh.RasterLayer(
                    name      = 'area',
                    path      = self.area_layer,
                    treatment = 'weight'
                    ))
            model_layers.append(aoh.GeojsonLayer(
                name    = f'{season} range (kba)',
                geojson = self.get_seasonal_ranges(assessment, season)
                ))
            model_parameters = aoh.ModelParameters(
                output   = str(output_path),
                additional_metadata = output_metadata,
                template = template_layer,
                layers   = model_layers,
                sid      = self.sid_layer
                )
            aoh.modeller(model_parameters = model_parameters)
        
        except Exception as e:
            output_path_err.write_text(traceback.format_exc())


    def run_range(self, assessment:redlistapi.Assessment, season:str):
        self.run_model(assessment, season, range_fallback = True)


    def run_species(self, assessment:redlistapi.Assessment):

        # get model seasons
        model_seasons = self.get_model_seasons(assessment)

        # run models
        for season in model_seasons:
            self.run_model(assessment, season)
        
        # if we are making the sid summaries, we want some range fallbacks.
        if self.sid_layer:

            # for this we will also need range seasons
            range_seasons = self.get_range_seasons(assessment)

            # if no model seasons but range seasons, run all range seasons
            if len(model_seasons) == 0:
                for season in range_seasons:
                    self.run_range(assessment, season)

            # cases where more range summaries can be made than model summaries
            # note that:
            # if model_seasons == {'breeding', 'nonbreeding'}, there is no need
            # to run ranges as all seasons are run explicitly.
            # if model_seasons == {'resident'}, there is no need to run ranges
            # as this is only possible if ranges are {'resident'} as well.
            # therefore the only remaining cases are below.
            elif len(model_seasons) == 1:
                # if model is only breeding
                if 'breeding' in model_seasons:
                    if 'resident' in range_seasons or 'nonbreeding' in range_seasons:
                        self.run_range(assessment, 'nonbreeding')
                # if model is only nonbreeding
                if 'nonbreeding' in model_seasons:
                    if 'resident' in range_seasons or 'breeding' in range_seasons:
                        self.run_range(assessment, 'breeding')

    def run_species_by_assessment_id(self, assid:int):
        sleep(1)
        assessment = self.assessment_factory.from_assessment_id(assessment_id=assid)
        self.run_species(assessment)

    def run_species_by_taxon_id(self, taxid:int):
        sleep(1)
        assessment = self.assessment_factory.from_taxid(taxid=taxid)
        self.run_species(assessment)

    def run_species_by_scientific_name(self, scientific_name:str):
        sleep(1)
        assessment = self.assessment_factory.from_scientific_name(
            genus_name   = scientific_name.split()[0],
            species_name = scientific_name.split()[1]
            )
        self.run_species(assessment)

    def run_species_by_json(self, json:str):
        assessment = self.assessment_factory.from_json(json)
        self.run_species(assessment)

    def get_all_assids(self):
        '''get a list of all assessment ids for the current red list version'''
        raise NotImplementedError










import aoh
import os

from   datetime import datetime
import redlistapi
from   redlistapi import spatial
import geojson
from osgeo import ogr

class kba_model_factory:
    def __init__(
            self,
            token,
            template,
            habitat_map,
            translator,
            elevation_map,
            area_layer,
            sid_layer,
            output_folder,
            output_name_prefix = None,
            output_name_by = 'assid',
            file_exists_behaviour = 'error',
            ranges = None
            ):
        self.token          = token
        self.ranges         = ranges
        self.template       = template
        self.habitat_map    = habitat_map
        self.translator     = translator
        self.elevation_map  = elevation_map
        self.area_layer     = area_layer
        self.sid_layer      = sid_layer
        self.output_folder  = output_folder
        self.output_name_prefix = output_name_prefix
        self.output_name_by = output_name_by
        self.file_exists_behaviour = file_exists_behaviour
        self.setup()

    def setup(self):
        self.assessment_factory = redlistapi.AssessmentFactory(token=self.token)

    def get_model_seasons(self, assessment:redlistapi.Assessment):
        '''get a list of seasons that can be modeled for assessment
        
        Accounts separately for range and habitat seasons, and then calculates
        the overall combinations
        '''
        # range seasons
        range_seasons = {
            f['properties']['season']
            for f in assessment.ranges_kba['features']
            }
        # evaluate combinations
        if len(range_seasons) == 3 or (len(range_seasons) == 2 and 'resident' in range_seasons):
            range_seasons = {'breeding', 'nonbreeding'}

        # habitat seasons
        habitat_seasons = set()
        # only account for for translateable habitats 
        habitats = assessment.assessment['habitats']
        if self.translator:
            habitats = [h for h in habitats if self.translator([h['code'].replace('_','.')])]        
        # habitat breeding season
        if any([
                (h['season'] or 'Seasonal Occurrence Unknown') in ('Breeding Season')
            and (h['suitability'] or 'Unknown') in ('Suitable', 'Unknown')
            for h in habitats
            ]):
            habitat_seasons.add('breeding')
        # habitat nonbreeding season
        if any([
                (h['season'] or 'Seasonal Occurrence Unknown') in ('Non-Breeding Season')
            and (h['suitability'] or 'Unknown') in ('Suitable', 'Unknown')
            for h in habitats
            ]):
            habitat_seasons.add('nonbreeding')
        # habitat resident season
        if any([
                (h['season'] or 'Seasonal Occurrence Unknown') in ('Resident', 'Seasonal Occurrence Unknown')
            and (h['suitability'] or 'Unknown') in ('Suitable', 'Unknown')
            for h in habitats
            ]):
            habitat_seasons.add('resident')
        # evaluate combinations
        if len(habitat_seasons) == 3 or (len(habitat_seasons) == 2 and 'resident' in habitat_seasons):
            habitat_seasons = {'breeding', 'nonbreeding'}

        # evaluate common combinations and return
        return range_seasons & habitat_seasons
    
    def get_model_range(self, assessment:redlistapi.Assessment, season:str):
        if season not in ('breeding', 'nonbreeding', 'resident'):
            raise ValueError("season must be one of 'breeding', 'nonbreeding', 'resident'")
        return geojson.FeatureCollection([
                f for f in assessment.ranges_kba['features']
                if f['properties']['season'] in {season, 'resident'}
                ])
        
    def get_model_habitats(self, assessment:redlistapi.Assessment, season:str):
            # tests
            if season not in ('breeding', 'nonbreeding', 'resident'):
                raise ValueError("season must be one of 'breeding', 'nonbreeding', 'resident'")
            # fix habitats
            habitats = aoh.fixer.habitat_fixer(assessment.assessment['habitats'])
            season_filter = {'Resident', 'Seasonal Occurrence Unknown'}
            if season == 'breeding':
                season_filter.add('Breeding Season')
            if season == 'nonbreeding':
                season_filter.add('Non-Breeding Season')
            suitability_filter = {'Suitable', 'Unknown'}
            return [
                h for h in habitats
                if  h['season']      in season_filter
                and h['suitability'] in suitability_filter
                ]
    
    def get_model_habitat_codes(self, assessment:redlistapi.Assessment, season:str):
        habitats = self.get_model_habitats(assessment=assessment, season=season)
        codes = [h['code'] for h in habitats]
        if self.translator:
            codes = [code.replace('_', '.') for code in codes]
            return self.translator(codes)
        else:
            return codes
    
    def get_model_elevations(self, assessment:redlistapi.Assessment):
        return aoh.fixer.elevation_fixer(
            elevation_lower = assessment.assessment.get('supplementary_info',{}).get('lower_elevation_limit'),
            elevation_upper = assessment.assessment.get('supplementary_info',{}).get('upper_elevation_limit')
            )

    def get_assessment_metadata(self, assessment:redlistapi.Assessment):
        return {
            'assessment id'  : assessment.assid,
            'taxon id'       : assessment.taxid,
            'scientific name': assessment.scientific_name,
            'model author'   : f"Daniele Baisero and KBA Secretariat ({datetime.now().year})",
            'model data'     : assessment.assessment.get('url')
            }

    def run_model(self, assessment:redlistapi.Assessment):

        # if not spatial, spatialise
        if not assessment.ranges:
            if self.ranges:
                ranges = ogr.Open(self.ranges, 0)
                layer = ranges.GetLayer()
                layer.SetAttributeFilter(f"id_no = {assessment.taxid}")
                assessment.ranges = geojson.FeatureCollection([
                    geojson.loads(feature.ExportToJson())
                    for feature in layer
                    ])
                ranges = None
            else:
                assessment = spatial.spatialise_assessment(assessment, self.token)

        # figure out assessment model seasons
        seasons = self.get_model_seasons(assessment)

        template_layer = aoh.modlib.RasterLayer(
            name = 'template',
            path = self.template,
            treatment = 'template'
            ) if self.template else None
        
        for season in seasons:

            output_file_name = '_'.join(filter(None,(
                self.output_name_prefix,                       # prefix part
                str(getattr(assessment, self.output_name_by)), # name by part
                season                                         # season part
                ))) + ('.csv.gz' if self.sid_layer else '.tif')
            
            output_file_path = os.path.join(self.output_folder, output_file_name)

            if os.path.exists(output_file_name) or os.path.exists(f'{output_file_name}.err'):
                if self.file_exists_behaviour == 'error':
                    raise ValueError({f"The file '{output_file_path}' already exists."})
                elif self.file_exists_behaviour == 'overwrite':
                    if os.path.exists(output_file_name):
                        os.remove(output_file_name)
                    if os.path.exists(f'{output_file_name}.err'):
                        os.remove(f'{output_file_name}.err')
                elif self.file_exists_behaviour == 'skip':
                    continue
                else:
                    raise ValueError(
                        'Invalid parameter for "file_exists_behaviour".'
                        "supported values are 'error', 'overwrite' and 'skip'."
                        )

            try:
                model_layers = []

                if self.habitat_map:
                    model_layers.append(aoh.modlib.RasterLayer(
                        name      = 'landcover',
                        path      = self.habitat_map,
                        treatment = 'discrete',
                        values    = self.get_model_habitat_codes(assessment, season)
                        ))

                if self.elevation_map:
                    model_layers.append(aoh.modlib.RasterLayer(
                        name      = 'elevation',
                        path      = self.elevation_map,
                        treatment = 'interval',
                        values    = self.get_model_elevations(assessment)
                        ))                

                if self.area_layer:
                    model_layers.append(aoh.modlib.RasterLayer(
                        name      = 'area',
                        path      = self.area_layer,
                        treatment = 'weight'
                        ))

                model_layers.append(aoh.modlib.GeojsonLayer(
                    name    = f'{season} range (kba)',
                    geojson = self.get_model_range(assessment, season)
                    ))

                model_parameters = aoh.modlib.ModelParameters(
                    output   = output_file_path,
                    additional_metadata = self.get_assessment_metadata(assessment=assessment),
                    template = template_layer,
                    layers   = model_layers,
                    sid      = self.sid_layer
                    )

                aoh.modeller(model_parameters = model_parameters)

            except Exception as e:
                with open(output_file_path + '.err', 'w') as file:
                    file.write(str(e))

    def run_model_by_assessment_id(self, assid:int):
        assessment = self.assessment_factory.from_assessment_id(assessment_id=assid)
        self.run_model(assessment)

    def run_model_by_taxon_id(self, taxid:int):
        assessment = self.assessment_factory.from_taxid(taxid=taxid)
        self.run_model(assessment)

    def run_model_by_scientific_name(self, scientific_name:str):
        assessment = self.assessment_factory.from_scientific_name(
            genus_name   = scientific_name.split()[0],
            species_name = scientific_name.split()[1]
            )
        self.run_model(assessment)

    def get_all_assids(self):
        '''get a list of all assessment ids for the current red list version'''
        raise NotImplementedError



def kba_api_modeller(

        ):
    """Automatically create a species model.

    Suitable for serial modelling using the IUCN API.

    The `species` will be modelled once if the species is resident, or twice if
    it has different breeding/nonbreeding ranges or habitat suitabilities.
    All appropriate models will be writen in the `path` folder using the
    `species` parameter as prefix and appripriate suitability as suffix.
    E.g.
        Canis_lupus_resident.gpkg
        3746_resident.gpkg
        Ursus_maritimus_breeding.gpkg
        Ursus_maritimus_nonbreeding.gpkg
        22823_breeding.gpkg
        22823_nonbreeding.gpkg
    
    If `sid` is provided, a species spatial summary output is returned

        parameters:
            species (int, str, iucn_modlib.Taxon): The species' binomial, SIS taxon id,
            or an iucn_modlib.Taxon object.
            path (str): The file path of the folder where to write the file.
            landc (str): The file path to the landcover file
            dem (str): The file path to the DEM file.
            mask (str): The file path to the mask vector file.
            token (str): A valid IUCN API token.
            area (str): Optional. The file path to the area file.
            sid (str): Optional. The file path to the spatial id file.
    """
    
#!/usr/bin/python3

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Union, Dict
import os
import json
import geojson
from geojson import GeoJSON # for some reason is needed externally
from ..lib.mask import make_mask
import warnings

# Setup GeoJSON max object size in MB (default = 200).
# From GDAL >= 3.5.2 value can be set to 0 for unlimited.
#gdal.SetConfigOption('OGR_GEOJSON_MAX_OBJ_SIZE', '5000')
# But in this implementation we are using GeoJSON directly? So using os variable
os.environ["OGR_GEOJSON_MAX_OBJ_SIZE"] = "5000"


@dataclass
class _ModelLayer:
    '''A primitive dataclass for model layers'''
    name : str
    def metadata(self):
        return asdict(self)


@dataclass
class TemplateLayer(_ModelLayer):
    '''A dataclass for disk-stored raster template'''
    path : str
    type : str = 'template'


@dataclass
class RasterLayer(_ModelLayer):
    '''A dataclass for disk-stored raster model layers'''
    path     : str
    treatment: str
    values   : Optional[List[Union[int, float]]] = field(default_factory=list)
    type     : str = 'raster'
    allow_empty_discrete : bool = False

    def __post_init__(self):
        valid_treatments = ('template', 'discrete', 'interval', 'mask', 'weight')

        if self.treatment not in valid_treatments:
            raise ValueError(f"{self.name}: treatment must be one of {valid_treatments}")

        if self.treatment in ('template', 'mask', 'weight'):
            if self.values:
                warnings.warn(
                    f"{self.name}: values will be ignored with '{self.treatment}' treatment."
                     "Leave values empty to not see this message."
                     )

        if self.treatment == 'discrete':
            #if len(self.values) == 0:
            if (not self.values) and (not self.allow_empty_discrete):
                raise ValueError(f"{self.name}: values must be provided with '{self.treatment}' treatment")

        if self.treatment == 'interval':
            if len(self.values) != 2:
                raise ValueError(f"{self.name}: values must be of length 2 when using '{self.treatment}' treatment")
        
        if not all(isinstance(value, (int, float)) for value in self.values):
            raise ValueError(f"{self.name}: values must be a list of numbers (int or float)")


@dataclass
class VectorLayer(_ModelLayer):
    '''A dataclass for disk-stored vector model layers'''
    path  : str
    filter: Optional[str] = None
    type  : str = 'vector'
        
    def as_raster(self, path, template):
        '''Writes the vector to disk as a raster mask, and returns a RasterLayer'''
        make_mask(input_vector=self.path, output_raster=path, template=template, mask_where=self.filter, compress = False)
        return RasterLayer(name=self.name, path=path, treatment='mask')


@dataclass
class GeojsonLayer(_ModelLayer):
    '''A dataclass for geojson model layers'''
    geojson: Union[str, GeoJSON]
    filter : Optional[str] = None
    path   : str = None
    type   : str = 'vector (in memory)'

    def __post_init__(self):
        if isinstance(self.geojson, GeoJSON):
            # cast as json string
            self.geojson = geojson.dumps(self.geojson)

    def metadata(self):
        output = asdict(self)
        del output['geojson']
        return output

    def as_raster(self, path, template):
        '''Writes the geojson to disk as a raster mask, and returns a RasterLayer'''

        vector_path = f'{os.path.splitext(path)[0]}.geojson'

        with open(vector_path, 'w') as file:
            file.write(self.geojson)
            #geojson.dump(self.geojson, file)

        vector_layer = VectorLayer(
            name = self.name,
            path = vector_path,
            filter = self.filter
            )
        
        return vector_layer.as_raster(path, template)


@dataclass
class ModelParameters:
    """An interface to provide Habitat Modeling parameters
    
    The methods call return the relevant values and should be what you program
    against, so that if the structure of ModelParameters changes, your
    implementation will remain functional.
        
    Parameters:
        output (str)    : file path where to save the model
        template (RasterLayer): a template raster for the output
        layers (list of ModelLayer): a list of ModelLayer instances
        sid (str)       : path to a spatial ID file
        metadata (dict) : a dictionary of metadata parameters for the output 
    """
    output  : str
    template: Optional[RasterLayer]
    layers  : Optional[List[_ModelLayer]] = field(default_factory=list)
    sid     : Optional[str] = None
    additional_metadata: Optional[Dict] = field(default_factory=dict)

    def __post_init__(self):
        if not self.template and any([isinstance(layer, (VectorLayer, GeojsonLayer)) for layer in self.layers]):
            raise ValueError("A template is needed if any layer is a VectorLayer or GeojsonLayer")

        if self.sid:
            warnings.warn(
                "sid is deprecated and will be removed in a future version."
                "Do not rely on it",
                PendingDeprecationWarning,
                stacklevel=2
                )
    
    def get_metadata(self):
        metadata = {}
        # additional metadata passed during creation of ModelParamenters (e.g. assid, taxid)
        if self.additional_metadata:
            metadata.update(self.additional_metadata)
        # template metadata
        if self.template:
            metadata['template'] = self.template.metadata()
        # layers metadata
        if self.layers:
            metadata['layers'] = [layer.metadata() for layer in self.layers]
        # cast all as strings via json.dumps. allows for complex metadata in the
        # layers.metadata() method.
        metadata = {k:json.dumps(v) for k,v in metadata.items()}
        return metadata

    def add_layer(self, layer):
        if layer.name in self.list_layers():
            raise ValueError('A layer with that name already exists.')
        else:
            self.layers.append(layer)
    
    def drop_layer(self, name):
        if name in self.list_layers():
            self.layers = [layer for layer in self.layers if layer.name != name]
        else:
            raise ValueError('A layer with that name does not exists.')

    def list_layers(self):
        '''List the layers'''
        return [layer.name for layer in self.layers]

    def get_layers(self):
        return self.layers

    def get_layer(self, name):
        '''Get the named layer'''
        for layer in self.layers:
            if layer.name == name:
                return layer
        raise ValueError('Layer not found.')
    
    def get_template(self):
        return self.template
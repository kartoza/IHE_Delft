"""Groups of the metadata editor of GeoNode 5.1, as the steps of GeoNode 4."""
import fnmatch

from django.utils import translation
from django.utils.translation import gettext

from geonode.metadata.handlers.abstract import MetadataHandler

# Runs after the handlers adding the fields (100)
LAYOUT_HANDLER_ORDER = 900

# (group title, fields), in the order they are shown
METADATA_GROUPS = (
    ('Basic Metadata', (
        'uuid', 'title', 'abstract', 'date', 'date_type', 'category',
        # Delft: project and keyword per category (keywords_*, see keywords.py)
        'group', 'collaborator_groups', 'keywords_*', 'keywords_other', 'hkeywords',
    )),
    ('Location and Licenses', (
        'language', 'license', 'attribution', 'regions',
        'data_quality_statement', 'restriction_code_type', 'constraints_other',
    )),
    ('Optional Metadata', (
        'edition', 'doi', 'purpose', 'supplemental_information',
        'temporal_extent_start', 'temporal_extent_end',
        'maintenance_frequency', 'spatial_representation_type',
        'linkedresources', 'contacts',
    )),
)

# Rules of the metadata form of GeoNode 4 Delft
# Hidden (the value is kept); Category is then not required anymore
HIDDEN_FIELDS = ('category', 'restriction_code_type', 'linkedresources')
# Hidden contacts (the Owner panel of GeoNode 4)
HIDDEN_CONTACTS = ('owner',)
REQUIRED_FIELDS = ('license',)
NOT_REQUIRED_FIELDS = ('category', 'constraints_other', 'data_quality_statement', 'attribution')


def _hide(subschema):
    subschema['ui:widget'] = 'hidden'


def _apply_rules(properties):
    for field in HIDDEN_FIELDS:
        if field in properties:
            _hide(properties[field])
    for field in REQUIRED_FIELDS:
        if field in properties:
            properties[field]['geonode:required'] = True
    for field in NOT_REQUIRED_FIELDS:
        if field in properties:
            properties[field]['geonode:required'] = False

    contacts = properties.get('contacts', {}).get('properties', {})
    for role in HIDDEN_CONTACTS:
        if role in contacts:
            _hide(contacts[role])

    # Maintenance frequency: "data" -> "output" (as GeoNode 4 Delft)
    for choice in properties.get('maintenance_frequency', {}).get('oneOf', []):
        if choice.get('title'):
            choice['title'] = choice['title'].replace('data', 'output').replace('Data', 'Output')


class LayoutHandler(MetadataHandler):

    def update_schema(self, jsonschema: dict, context: dict, lang=None):
        properties = jsonschema['properties']
        ordered = {}
        with translation.override(lang):
            for title, fields in METADATA_GROUPS:
                group = gettext(title)
                for pattern in fields:
                    # "keywords_*": every field starting with "keywords_", in schema order
                    for field in fnmatch.filter(properties, pattern):
                        if field in ordered:
                            continue
                        subschema = properties[field]
                        subschema.setdefault('ui:options', {})['geonode-ui:group'] = group
                        ordered[field] = subschema
        # Fields not in a group (e.g. added later) stay at the end, in "General"
        for field, subschema in properties.items():
            ordered.setdefault(field, subschema)
        _apply_rules(ordered)
        jsonschema['properties'] = ordered
        return jsonschema

    def get_jsonschema_instance(self, resource, field_name, context, errors, lang=None):
        pass

    def update_resource(self, resource, field_name, json_instance, context, errors, **kwargs):
        pass

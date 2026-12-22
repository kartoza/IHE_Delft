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
        jsonschema['properties'] = ordered
        return jsonschema

    def get_jsonschema_instance(self, resource, field_name, context, errors, lang=None):
        pass

    def update_resource(self, resource, field_name, json_instance, context, errors, **kwargs):
        pass

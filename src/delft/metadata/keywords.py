"""Keywords by keyword category in the metadata editor of GeoNode 5.1."""
import logging

from django.urls import reverse
from django.utils.translation import gettext as _

from geonode.base.models import HierarchicalKeyword
from geonode.metadata.handlers.abstract import MetadataHandler

logger = logging.getLogger(__name__)

HANDLER_ID = 'delft_keywords'
OTHER_PARENT = '_other'
FIELD_PREFIX = 'keywords_'
OTHER_FIELD = f'{FIELD_PREFIX}other'
MAX_KEYWORDS = 4

# Values of a category for a resource without keywords (a new resource)
DEFAULT_VALUES = {
    'phases': ['Phase 3'],
}


def _categories():
    """Top level keywords with children, in the order of their extension."""
    return HierarchicalKeyword.objects.filter(depth=1, numchild__gte=1).order_by(
        'hierarchicalkeywordextension__order', 'name'
    )


def _field_name(slug):
    return FIELD_PREFIX + slug.replace('-', '_')


class KeywordsHandler(MetadataHandler):

    def update_schema(self, jsonschema, context, lang=None):
        properties = jsonschema['properties']
        # Replaced by the fields below (its handler is then never called)
        properties.pop('hkeywords', None)

        for category in _categories():
            properties[_field_name(category.slug)] = {
                'type': 'array',
                'title': _(category.name),
                'items': {'type': 'string'},
                'uniqueItems': True,
                'minItems': 1,
                'maxItems': MAX_KEYWORDS,
                'ui:options': {
                    'geonode-ui:autocomplete': {
                        'url': reverse('delft_metadata_autocomplete_keywords', args=[category.slug]),
                        'creatable': False,
                    },
                },
                'geonode:handler': HANDLER_ID,
                'geonode:required': True,
                'delft:parent': category.slug,
            }
        properties[OTHER_FIELD] = {
            'type': 'array',
            'title': _('Keywords'),
            'items': {'type': 'string'},
            'uniqueItems': True,
            'ui:options': {
                'geonode-ui:autocomplete': {
                    'url': reverse('delft_metadata_autocomplete_keywords', args=[OTHER_PARENT]),
                    'creatable': True,
                },
            },
            'geonode:handler': HANDLER_ID,
            'delft:parent': OTHER_PARENT,
        }
        return jsonschema

    def load_serialization_context(self, resource, jsonschema, context):
        keywords = list(resource.keywords.all()) if resource else []
        by_parent = {}
        for keyword in keywords:
            if keyword.depth == 1 and keyword.numchild == 0:
                by_parent.setdefault(OTHER_PARENT, []).append(keyword.name)
            elif keyword.depth == 2:
                by_parent.setdefault(keyword.get_parent().slug, []).append(keyword.name)
        context[HANDLER_ID] = {'schema': jsonschema, 'by_parent': by_parent, 'empty': not keywords}

    def get_jsonschema_instance(self, resource, field_name, context, errors, lang=None):
        data = context[HANDLER_ID]
        parent = data['schema']['properties'][field_name]['delft:parent']
        values = sorted(data['by_parent'].get(parent, []))
        if not values and data['empty']:
            values = list(DEFAULT_VALUES.get(parent, []))
        return values

    def load_deserialization_context(self, resource, jsonschema, context):
        context[HANDLER_ID] = {'fields': {}, 'schema': jsonschema, 'error': False}

    def update_resource(self, resource, field_name, json_instance, context, errors, **kwargs):
        jsonschema = context[HANDLER_ID]['schema']
        subschema = jsonschema['properties'][field_name]
        values = [v.strip() for v in (json_instance.get(field_name) or []) if v and v.strip()]
        values = list(dict.fromkeys(values))

        if subschema.get('geonode:required') and not values:
            self._set_error(errors, [field_name], _('%(field)s is required.') % {'field': subschema['title']})
            context[HANDLER_ID]['error'] = True
            return
        if subschema.get('maxItems') and len(values) > subschema['maxItems']:
            self._set_error(
                errors, [field_name],
                _('Select at most %(max)s %(field)s.') % {'max': subschema['maxItems'], 'field': subschema['title']}
            )
            context[HANDLER_ID]['error'] = True
            return
        context[HANDLER_ID]['fields'][field_name] = (subschema['delft:parent'], values)

    def pre_save(self, resource, json_instance, context, errors, **kwargs):
        data = context.get(HANDLER_ID, {})
        fields = data.get('fields')
        if not fields or data.get('error'):
            # Nothing sent (partial update) or a field has an error: keep the keywords as they are
            return

        keywords = []
        # Parents of the fields that were sent: the other ones are not changed
        covered_parents = set()
        for field_name, (parent, values) in fields.items():
            covered_parents.add(parent)
            if parent == OTHER_PARENT:
                for name in values:
                    keyword = HierarchicalKeyword.objects.filter(
                        depth=1, numchild=0, name__iexact=name
                    ).first() or HierarchicalKeyword.add_root(name=name)
                    keywords.append(keyword)
            else:
                category = HierarchicalKeyword.objects.filter(slug=parent).first()
                if category:
                    keywords += list(category.get_children().filter(name__in=values))

        # Keep the keywords that are not shown in the fields
        for keyword in resource.keywords.all():
            if keyword.depth == 1 and keyword.numchild == 0:
                parent_slug = OTHER_PARENT
            elif keyword.depth == 2:
                parent_slug = keyword.get_parent().slug
            else:
                parent_slug = None
            if parent_slug not in covered_parents:
                keywords.append(keyword)

        resource.keywords.clear()
        if keywords:
            resource.keywords.add(*dict.fromkeys(keywords))

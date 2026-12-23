"""Project (group) of the resource in the metadata editor of GeoNode 5.1."""
from django.urls import reverse
from django.utils.translation import gettext as _

from geonode.groups.models import GroupProfile
from geonode.metadata.handlers.abstract import MetadataHandler

from delft.collaborator_groups import get_collaborator_groups, set_collaborator_groups

HANDLER_ID = 'delft_project'
FIELD = 'group'
COLLABORATORS_FIELD = 'collaborator_groups'


class ProjectHandler(MetadataHandler):

    def update_schema(self, jsonschema, context, lang=None):
        jsonschema['properties'][FIELD] = {
            'type': 'object',
            'title': _('Project profile'),
            'properties': {
                'id': {'type': 'string'},
                'label': {'type': 'string'},
            },
            'required': ['id'],
            'ui:options': {
                'geonode-ui:autocomplete': reverse('metadata_autocomplete_groups'),
            },
            'geonode:handler': HANDLER_ID,
            'geonode:required': True,
        }
        # Every project can be a collaborator (the main project is ignored)
        jsonschema['properties'][COLLABORATORS_FIELD] = {
            'type': 'array',
            'title': _('Collaborator project profiles'),
            'items': {
                'type': 'object',
                'properties': {
                    'id': {'type': 'string'},
                    'label': {'type': 'string'},
                },
            },
            'ui:options': {
                'geonode-ui:autocomplete': reverse('delft_metadata_autocomplete_collaborator_groups'),
            },
            'geonode:handler': HANDLER_ID,
        }
        return jsonschema

    def get_jsonschema_instance(self, resource, field_name, context, errors, lang=None):
        if field_name == COLLABORATORS_FIELD:
            return [
                {'id': str(group.pk), 'label': group.groupprofile.title}
                for group in get_collaborator_groups(resource).select_related('groupprofile')
                .order_by('groupprofile__title')
            ]
        profile = GroupProfile.objects.filter(group=resource.group).first() if resource.group else None
        return {'id': str(profile.pk), 'label': profile.title} if profile else None

    def update_resource(self, resource, field_name, json_instance, context, errors, **kwargs):
        if field_name == COLLABORATORS_FIELD:
            # Saved after the main project (post_save), which is excluded
            context[HANDLER_ID] = [
                str(item.get('id')) for item in (json_instance.get(field_name) or []) if item and item.get('id')
            ]
            return

        value = json_instance.get(field_name) or {}
        profile = GroupProfile.objects.filter(pk=value.get('id')).first() if value.get('id') else None
        if not profile:
            self._set_error(errors, [field_name], _('Project profile is required.'))
            return

        user = context.get('user')
        if user and not (user.is_superuser or user.is_staff) \
                and not user.groups.filter(pk=profile.group_id).exists():
            self._set_error(errors, [field_name], _('You do not have permission to use this project.'))
            return

        resource.group = profile.group
        context.setdefault('base', {})['group'] = profile.group

    def post_save(self, resource, json_instance, context, errors, **kwargs):
        group_ids = context.get(HANDLER_ID)
        if group_ids is not None:
            set_collaborator_groups(resource, group_ids)

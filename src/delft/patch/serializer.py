import json

from geonode.base.api.serializers import (
    SimpleRegionSerializer, ResourceBaseSerializer
)
from geonode.groups.models import GroupProfile

from delft.collaborator_groups import get_collaborator_groups


def region_to_representation(self, instance):
    data = super(SimpleRegionSerializer, self).to_representation(instance)
    data['parents'] = [{
        'code': parent.code,
        'name': parent.name,
    } for parent in instance.get_ancestors() if parent.code != 'GLO']
    return data


SimpleRegionSerializer.to_representation = region_to_representation


def resource_base_to_representation(self, instance):
    data = super(ResourceBaseSerializer, self).to_representation(instance)
    try:
        data['maintenance_frequency_title'] = \
            instance.maintenance_frequency_title().replace('Data', 'Output')
    except IndexError:
        pass
    data['language_title'] = instance.language_title()
    if data.get('license') and instance.license:
        data['license_title'] = instance.license.name_long or instance.license.name
    try:
        data['group']['title'] = instance.group.groupprofile.title
    except Exception:
        pass
    data['collaborator_groups'] = [
        {
            'pk': profile.group_id,
            'name': profile.group.name,
            'title': profile.title,
            'slug': profile.slug,
        }
        for profile in GroupProfile.objects.filter(
            group__in=get_collaborator_groups(instance)
        ).select_related('group').order_by('title')
    ]
    return data


ResourceBaseSerializer.to_representation = resource_base_to_representation

_resource_base_to_internal_value = ResourceBaseSerializer.to_internal_value


def resource_base_to_internal_value(self, data):
    group = data.get('group') if hasattr(data, 'get') else None
    if isinstance(group, str) and group.startswith('{'):
        try:
            group = json.loads(group)
        except ValueError:
            group = None
    if isinstance(group, dict) and 'title' in group:
        data = data.copy()
        data['group'] = {key: value for key, value in group.items() if key != 'title'}
    return _resource_base_to_internal_value(self, data)


ResourceBaseSerializer.to_internal_value = resource_base_to_internal_value

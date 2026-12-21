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

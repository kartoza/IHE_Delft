"""Collaborator groups of a resource."""

import logging

from django.contrib.auth.models import Group
from django.db.models import Q

from delft.models import ResourceBaseExtension

logger = logging.getLogger(__name__)

COLLABORATOR_PERMISSIONS = ["view_resourcebase", "download_resourcebase"]
FIELD_NAME = "resource-collaborator_groups"
FIELD_PRESENT_NAME = "resource-collaborator_groups_present"


def get_collaborator_group_choices():
    """Groups that can be selected as collaborator."""
    return Group.objects.filter(groupprofile__isnull=False).order_by(
        "groupprofile__title"
    )


def get_collaborator_groups(resource):
    """Return collaborator groups of a resource."""
    if not resource or not resource.pk:
        return Group.objects.none()
    resource = resource.get_self_resource()
    return Group.objects.filter(collaborated_resources__resource=resource)


def group_or_collaborator_query(group_names, prefix=""):
    """Query for resources under group and collaborators."""
    return Q(**{f"{prefix}group__name__in": group_names}) | Q(
        **{f"{prefix}resourcebaseextension__collaborator_groups__name__in": group_names}
    )


def set_collaborator_groups(resource, group_ids):
    """Save collaborator groups of a resource."""
    resource = resource.get_self_resource()
    ids = [_id for _id in group_ids if str(_id).isdigit()]
    groups = get_collaborator_group_choices().filter(id__in=ids)
    if resource.group_id:
        groups = groups.exclude(id=resource.group_id)

    extension, _ = ResourceBaseExtension.objects.get_or_create(resource=resource)
    extension.collaborator_groups.set(groups)


def add_collaborator_permissions(resource, perm_spec):
    """Add view and download perms of collaborator groups to perm_spec."""
    if not resource or not isinstance(perm_spec, dict):
        return perm_spec
    groups = perm_spec.setdefault("groups", {})
    for group in get_collaborator_groups(resource):
        key = group
        if key not in groups and group.name in groups:
            key = group.name
        groups[key] = list(set(list(groups.get(key, [])) + COLLABORATOR_PERMISSIONS))
    return perm_spec


def remove_group_permissions(resource, groups):
    """Remove all permissions of the groups from the resource."""
    resource = resource.get_self_resource()
    group_ids = [group.id for group in groups if group.id != resource.group_id]
    if not group_ids:
        return
    perm_spec = resource.get_all_level_info()
    perm_spec["groups"] = {
        group: perms
        for group, perms in perm_spec["groups"].items()
        if group.id not in group_ids
    }
    resource.set_permissions(perm_spec)

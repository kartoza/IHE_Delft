"""Patch for collaborator groups permissions.

Every permission computation of GeoNode includes view and download
permissions for the collaborator groups, so they are not lost when
GeoNode resets the group permissions (e.g. the main group changes).
"""
import logging

from geonode.security.utils import AdvancedSecurityWorkflowManager

from delft.collaborator_groups import add_collaborator_permissions

logger = logging.getLogger(__name__)

_original_get_permissions = AdvancedSecurityWorkflowManager.get_permissions


def get_permissions_with_collaborators(
        uuid, /, instance=None, permissions={}, created=False,
        approval_status_changed=False, group_status_changed=False):
    perm_spec = _original_get_permissions(
        uuid, instance=instance, permissions=permissions, created=created,
        approval_status_changed=approval_status_changed,
        group_status_changed=group_status_changed
    )
    try:
        resource = instance or AdvancedSecurityWorkflowManager.get_instance(
            uuid
        )
        perm_spec = add_collaborator_permissions(resource, perm_spec)
    except Exception as e:
        logger.exception(e)
    return perm_spec


AdvancedSecurityWorkflowManager.get_permissions = staticmethod(
    get_permissions_with_collaborators
)

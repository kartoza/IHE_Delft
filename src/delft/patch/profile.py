"""Patch the global permissions of a user with the filer permissions."""
import logging

from django.contrib.auth.models import Permission
from geonode.people.models import Profile

logger = logging.getLogger(__name__)

# Codename of the filer permission -> permission name used by Delft
FILER_PERMISSIONS = {
    'add_file': 'add_file',
    'change_file': 'change_file',
    'delete_file': 'delete_file',
    'view_file': 'view_file',
    'add_folder': 'add_folder',
    'change_folder': 'change_folder',
    'delete_folder': 'delete_folder',
    'view_folder': 'view_folder',
    'can_use_directory_listing': 'can_use_directory_listing',
}

_original_perms = Profile.perms


def filer_perms(user):
    """Return the filer permissions of the user."""
    if user.is_superuser or user.is_staff:
        perms = set(FILER_PERMISSIONS.values())
    else:
        codenames = Permission.objects.filter(
            content_type__app_label='filer',
            group__user=user
        ).values_list('codename', flat=True).distinct()
        perms = {
            FILER_PERMISSIONS[codename] for codename in codenames
            if codename in FILER_PERMISSIONS
        }
    return perms


@property
def perms(self):
    """Permissions of GeoNode plus the filer permissions."""
    perms = list(_original_perms.fget(self))
    try:
        perms += [perm for perm in filer_perms(self) if perm not in perms]
    except Exception as e:
        logger.exception(e)
    return perms


Profile.perms = perms

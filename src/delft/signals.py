from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models.signals import post_save, m2m_changed
from django.dispatch import receiver
from geonode.groups.models import GroupProfile

from delft.collaborator_groups import remove_group_permissions
from delft.models import ResourceBaseExtension

User = get_user_model()


def check_user_group(user):
    """Check user to contributor or not based on group profile they have."""
    contributor_group = Group.objects.get(name='contributors')
    if contributor_group:
        groups = user.groups.filter(
            id__in=GroupProfile.objects.all().values_list('group_id')
        )
        if groups.count():
            contributor_group.user_set.add(user)
        else:
            contributor_group.user_set.remove(user)


@receiver(post_save, sender=User)
def add_or_remove_user_as_contributor(sender, instance, **kwargs):
    """Remove or Add user as contributor
    based on the number of group profile he has."""
    check_user_group(instance)


def handle_m2m_changed(sender, instance, action, **kwargs):
    if action == 'post_add' or action == 'post_remove':
        if instance.__class__ == User:
            check_user_group(instance)


m2m_changed.connect(handle_m2m_changed, sender=User.groups.through)


@receiver(m2m_changed, sender=ResourceBaseExtension.collaborator_groups.through)
def sync_collaborator_permissions(sender, instance, action, reverse, pk_set, **kwargs):
    """Give or remove view & download permissions of collaborator groups."""
    if reverse:
        # Changed from the group side: sync every affected resource.
        extensions = ResourceBaseExtension.objects.filter(pk__in=pk_set or [])
        if action == "pre_clear":
            instance._delft_cleared_extensions = list(
                instance.collaborated_resources.all()
            )
            return
        if action == "post_clear":
            extensions = getattr(instance, "_delft_cleared_extensions", [])
        if action in ("post_add",):
            for extension in extensions:
                extension.resource.set_permissions()
        elif action in ("post_remove", "post_clear"):
            for extension in extensions:
                remove_group_permissions(extension.resource, [instance])
        return

    resource = instance.resource
    if action == "pre_clear":
        instance._delft_cleared_groups = list(instance.collaborator_groups.all())
    elif action == "post_add":
        resource.set_permissions()
    elif action == "post_remove":
        remove_group_permissions(resource, Group.objects.filter(pk__in=pk_set or []))
    elif action == "post_clear":
        remove_group_permissions(
            resource, getattr(instance, "_delft_cleared_groups", [])
        )

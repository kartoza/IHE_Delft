from django.db import models

from geonode.base.models import HierarchicalKeyword, Region, ResourceBase
from geonode.groups.models import GroupProfile, Group


class _ResourceExtension(models.Model):
    """Extension of resource."""

    featured = models.BooleanField(
        default=False, help_text='Show it to homepage.'
    )
    description = models.TextField(null=True, blank=True)
    icon = models.ImageField(upload_to='delft/icon', null=True, blank=True)
    order = models.IntegerField(
        default=0,
        help_text=(
            'Order of the output in the landing page. '
            'The order is based on the order of number. '
            'On landing page, the order is from left to right '
            'and top to bottom. '
            'If there are outputs that are outputs that has order number, '
            'the order for those outputs are using name.'
        )
    )

    class Meta:
        abstract = True


class HierarchicalKeywordExtension(_ResourceExtension):
    """Extension of keyword."""

    keyword = models.OneToOneField(
        HierarchicalKeyword, on_delete=models.CASCADE
    )
    is_initial = models.BooleanField(
        default=False,
        help_text='This is the keywords that will be used on metadata form.'
    )

    def __str__(self):
        return self.keyword.slug


class RegionExtension(_ResourceExtension):
    """Extension of region."""

    region = models.OneToOneField(
        Region, on_delete=models.CASCADE
    )

    def __str__(self):
        return self.region.name


class GroupProfileExtension(models.Model):
    """Extension of GroupProfile."""

    group_profile = models.OneToOneField(
        GroupProfile, on_delete=models.CASCADE
    )
    featured = models.BooleanField(
        default=False, help_text='Show it to homepage.'
    )

    def __str__(self):
        return self.group_profile.title


class ResourceBaseExtension(models.Model):
    """Extension of GroupProfile."""

    resource = models.OneToOneField(
        ResourceBase, on_delete=models.CASCADE
    )
    featured = models.BooleanField(
        default=False, help_text='Show it to homepage.'
    )
    order = models.IntegerField(
        default=0,
        help_text=(
            'Order of the output in the landing page. '
            'The order is based on the order of number. '
            'On landing page, the order is from left to right '
            'and top to bottom. '
            'If there are outputs that are outputs that has order number, '
            'the order for those outputs are using name.'
        )
    )
    collaborator_groups = models.ManyToManyField(
        Group,
        blank=True,
        related_name="collaborated_resources",
        help_text="Other groups collaborating on this output.",
    )

    def __str__(self):
        return self.resource.title

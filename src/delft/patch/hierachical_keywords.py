"""Patch validation for auth model."""

from geonode.base.api.serializers import SimpleHierarchicalKeywordSerializer


def new_to_representation(self, value):
    parent = value.get_parent()
    return {
        'name': value.name,
        'slug': value.slug,
        'parent_slug': parent.slug if parent else None,
        'parent_name': parent.name if parent else None,
        'parent_order': _order(parent),
    }


def _order(keyword):
    try:
        return keyword.hierarchicalkeywordextension.order if keyword else None
    except Exception:
        return None


SimpleHierarchicalKeywordSerializer.to_representation = new_to_representation

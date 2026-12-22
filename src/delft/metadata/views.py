"""Autocomplete of the metadata editor of Delft."""
from dal import autocomplete

from geonode.base.models import HierarchicalKeyword
from geonode.base.views import HierarchicalKeywordAutocomplete

from delft.collaborator_groups import get_collaborator_group_choices
from delft.metadata.keywords import OTHER_PARENT


class KeywordsByParentAutocomplete(HierarchicalKeywordAutocomplete):
    """Children of the keyword <parent>, as names (like the hkeywords field).

    For "_other": the top level keywords without children that are proposed
    by default (is_initial), new keywords can still be typed.
    """
    filter_arg = 'name__icontains'

    def get_queryset(self):
        parent = self.kwargs.get('parent')
        if parent == OTHER_PARENT:
            qs = HierarchicalKeyword.objects.filter(
                depth=1, numchild=0,
                hierarchicalkeywordextension__is_initial=True
            )
        else:
            keyword = HierarchicalKeyword.objects.filter(slug=parent).first()
            qs = keyword.get_children() if keyword else HierarchicalKeyword.objects.none()
        if self.q:
            qs = qs.filter(**{self.filter_arg: self.q})
        return qs.order_by('name')

    def get_results(self, context):
        return [result.name for result in context['object_list']]


class CollaboratorGroupsAutocomplete(autocomplete.Select2QuerySetView):
    """Projects that can be collaborator: every group with a profile."""

    def get_queryset(self):
        qs = get_collaborator_group_choices().select_related('groupprofile')
        if self.q:
            qs = qs.filter(groupprofile__title__icontains=self.q)
        return qs

    def get_results(self, context):
        return [
            {'id': str(group.pk), 'label': group.groupprofile.title}
            for group in context['object_list']
        ]

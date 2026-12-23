import logging

from django.db.models import Q

from delft.collaborator_groups import group_or_collaborator_query
from delft.serializer import (
    GroupProfileSerializerWithCount,
    HierarchicalKeywordSerializerByParent
)
from delft.utils import is_user_filer_url
from geonode.base.api.views import (
    HierarchicalKeywordViewSet, ResourceBaseViewSet, GroupViewSet
)
from geonode.base.models import HierarchicalKeyword
from geonode.base.views import HierarchicalKeywordAutocomplete
from geonode.documents.api.views import DocumentViewSet
from geonode.groups.models import GroupProfile
from rest_framework.filters import BaseFilterBackend
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class GroupViewSetWithCount(GroupViewSet):
    """API endpoint that lists groups."""

    serializer_class = GroupProfileSerializerWithCount


class HierarchicalKeywordAutocompleteByParent(
    HierarchicalKeywordAutocomplete
):
    """API endpoint that lists hierarchical keywords."""

    def get_queryset(self):
        qs = super(
            HierarchicalKeywordAutocompleteByParent, self
        ).get_queryset().order_by('name')

        try:
            keyword = HierarchicalKeyword.objects.get(
                slug=self.request.GET.get('parent', 'NONE')
            )
            qs = keyword.get_children()
        except HierarchicalKeyword.DoesNotExist:
            if self.request.GET.get('parent', 'NONE') == '_other':
                qs = qs.filter(depth=1, numchild=0)

        if self.q:
            qs = qs.filter(**{self.filter_arg: self.q})
        if self.request.GET.get('is_init', False):
            qs = qs.filter(hierarchicalkeywordextension__is_initial=True)
        return qs


class HierarchicalKeywordViewSetByParent(HierarchicalKeywordViewSet):
    """API endpoint that lists hierarchical keywords."""

    serializer_class = HierarchicalKeywordSerializerByParent

    def get_queryset(self):
        qs = HierarchicalKeyword.objects.all()

        try:
            keyword = HierarchicalKeyword.objects.get(
                slug=self.request.GET.get('parent', 'NONE')
            )
            qs = keyword.get_children()
        except HierarchicalKeyword.DoesNotExist:
            if self.request.GET.get('parent', 'NONE') == '_other':
                qs = qs.filter(depth=1, numchild=0)
                if 'filter{slug.icontains}' not in self.request.GET.keys():
                    qs = qs.filter(
                        hierarchicalkeywordextension__is_initial=True
                    )

        return qs


class KeywordsFilter(BaseFilterBackend):
    """Filter resource by the keywords of a keyword category."""

    def filter_queryset(self, request, queryset, view):
        filtered = False
        for key in request.query_params.keys():
            if 'keywords{' in key:
                keywords = request.query_params.getlist(key, [])
                if keywords:
                    queryset = queryset.filter(keywords__slug__in=keywords)
                    filtered = True
        return queryset.distinct() if filtered else queryset


class ByProfileFilter(BaseFilterBackend):
    """Filter resource by accessed profile.

    Includes resources where the profile is a collaborator group.
    """

    def filter_queryset(self, request, queryset, view):
        for key in request.query_params.keys():
            if key == 'by-profile':
                if not request.user.is_staff:
                    group_ids = GroupProfile.groups_for_user(
                        request.user
                    ).values_list('group')
                    queryset = queryset.filter(
                        Q(group__in=group_ids) |
                        Q(
                            resourcebaseextension__collaborator_groups__in=(
                                group_ids
                            )
                        )
                    ).distinct()
        return queryset


class GroupWithCollaboratorsMixin:
    """Mixin for requesting group as also collaborator."""

    GROUP_FILTER_SPECS = {
        'group.name.in': 'name',
        'group.name': 'name',
        'group.in': 'id',
        'group': 'id',
    }

    def _requested_groups(self, request):
        """Requested values by Group field: {'name': [...], 'id': [...]}."""
        values = {}
        for spec, field in self.GROUP_FILTER_SPECS.items():
            for key in (f'filter{{{spec}}}', f'filter{{{spec}}}[]'):
                for value in request.query_params.getlist(key):
                    values.setdefault(field, []).extend(
                        item.strip() for item in value.split(',')
                        if item.strip()
                    )
        if 'id' in values:
            values['id'] = [v for v in values['id'] if v.isdigit()]
        return {field: items for field, items in values.items() if items}

    def get_request_feature(self, name, raw=False):
        feature = super().get_request_feature(name, raw=raw)
        if name == self.FILTER and not raw and isinstance(feature, dict):
            feature = {
                spec: value for spec, value in feature.items()
                if spec not in self.GROUP_FILTER_SPECS
            }
        return feature

    def get_extra_filters(self, request):
        extra_filters = super().get_extra_filters(request)
        for field, values in self._requested_groups(request).items():
            query = group_or_collaborator_query(values, field=field)
            extra_filters = query if not extra_filters else (
                extra_filters & query
            )
        return extra_filters


class ResourceBaseViewSetWithKeywords(
    GroupWithCollaboratorsMixin, ResourceBaseViewSet
):
    """API endpoint that allows base resources to be viewed or edited."""

    filter_backends = [
        *ResourceBaseViewSet.filter_backends, KeywordsFilter, ByProfileFilter
    ]


class DocumentViewSetWithProfile(GroupWithCollaboratorsMixin, DocumentViewSet):
    """API endpoint that allows base resources to be viewed or edited."""

    filter_backends = [*DocumentViewSet.filter_backends, ByProfileFilter]


class UserFilerUrlAPI(APIView):
    """Return User Filer URL."""

    def get(self, request):
        """Return User Filer URL."""
        return Response(is_user_filer_url(request.user))

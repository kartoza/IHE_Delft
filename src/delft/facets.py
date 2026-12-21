"""Delft facets for the GeoNode 5 catalogue filters.

Replaces the GeoNode 4 client patch that queried
/api/v2/keywords?parent=<slug> for every keyword category.
"""

import logging

from django.db.models import Count
from django.utils.translation import gettext_lazy as _

from geonode.base.models import HierarchicalKeyword
from geonode.facets.models import (
    DEFAULT_FACET_PAGE_SIZE,
    FACET_TYPE_KEYWORD,
    FacetProvider
)
from geonode.facets.providers.group import GroupFacetProvider
from geonode.facets.views import GetFacetView, ListFacetsView
from geonode.security.utils import get_visible_resources

logger = logging.getLogger(__name__)

OTHER_PARENT = '_other'


class ProjectFacetProvider(GroupFacetProvider):
    """Group facet labelled "Projects", items labelled with the
    group profile title (like the GeoNode 4 Delft client)."""

    def get_info(self, lang='en', **kwargs) -> dict:
        info = super().get_info(lang=lang, **kwargs)
        info['label'] = _('Projects')
        return info

    @staticmethod
    def _use_titles(topics):
        from geonode.groups.models import GroupProfile
        titles = dict(
            GroupProfile.objects.filter(
                group_id__in=[t['key'] for t in topics]
            ).values_list('group_id', 'title')
        )
        for topic in topics:
            topic['label'] = titles.get(topic['key']) or topic['label']
        return topics

    def get_facet_items(self, queryset, *args, topic_contains=None, **kwargs):
        # Delft: search projects by title, not by group name (IHE_Delft#44)
        if topic_contains:
            from geonode.groups.models import GroupProfile
            group_ids = GroupProfile.objects.filter(
                title__icontains=topic_contains
            ).values_list('group_id', flat=True)
            queryset = queryset.filter(group__id__in=list(group_ids))
        cnt, topics = super().get_facet_items(
            queryset, *args, topic_contains=None, **kwargs
        )
        return cnt, self._use_titles(topics)

    def get_topics(self, keys, lang='en', **kwargs):
        return self._use_titles(super().get_topics(keys, lang, **kwargs))

    @classmethod
    def register(cls, registry, **kwargs) -> None:
        registry.register_facet_provider(cls(**kwargs))


class KeywordParentFacetProvider(FacetProvider):
    """Facet with the keywords under one parent keyword.

    One facet is registered for every top level keyword that has children
    (Phases, Thematic areas, ...), plus one for the top level keywords
    without children ("Other").

    Every facet has its own filter key, filter_keywords{<parent>.slug.in},
    handled by delft.api.KeywordsFilter: values inside one facet are OR-ed,
    different facets are AND-ed. The key starts with "filter" so the client
    clears it together with the other filters.
    """

    def __init__(self, parent_slug, label, order, **kwargs):
        super().__init__(**kwargs)
        self.parent_slug = parent_slug
        self.label = label
        self.config['order'] = order

    @property
    def name(self) -> str:
        return f"keyword-{self.parent_slug.strip('_')}"

    def get_info(self, lang='en', **kwargs) -> dict:
        return {
            'name': self.name,
            'filter': f'filter_keywords{{{self.parent_slug}.slug.in}}',
            'label': self.label,
            'type': FACET_TYPE_KEYWORD,
        }

    def _keywords(self):
        if self.parent_slug == OTHER_PARENT:
            return HierarchicalKeyword.objects.filter(depth=1, numchild=0)
        try:
            parent = HierarchicalKeyword.objects.get(slug=self.parent_slug)
        except HierarchicalKeyword.DoesNotExist:
            return HierarchicalKeyword.objects.none()
        return parent.get_children()

    def get_facet_items(
        self,
        queryset=None,
        start: int = 0,
        end: int = DEFAULT_FACET_PAGE_SIZE,
        lang='en',
        topic_contains: str = None,
        keys: set = {},
        **kwargs,
    ) -> (int, list):
        filters = {'resourcebase__in': queryset}
        if topic_contains:
            filters['name__icontains'] = topic_contains
        if keys:
            filters['slug__in'] = keys

        q = (
            self._keywords().filter(**filters)
            .values('slug', 'name')
            .annotate(count=Count('resourcebase'))
            .order_by('-count', 'name')
        )
        cnt = q.count()
        topics = [
            {'key': r['slug'], 'label': r['name'], 'count': r['count']}
            for r in q[start:end]
        ]
        return cnt, topics

    def get_topics(self, keys: list, lang='en', **kwargs) -> list:
        q = self._keywords().filter(slug__in=keys).values('slug', 'name')
        return [{'key': r['slug'], 'label': r['name']} for r in q]

    @classmethod
    def register(cls, registry, **kwargs) -> None:
        config = kwargs.get('config', {})
        order = config.get('order', 0)

        parents = HierarchicalKeyword.objects.filter(
            depth=1, numchild__gt=0
        ).order_by('hierarchicalkeywordextension__order', 'name')
        for idx, parent in enumerate(parents):
            registry.register_facet_provider(
                cls(parent.slug, parent.name, order + idx, **kwargs)
            )
        registry.register_facet_provider(
            cls(
                OTHER_PARENT, _('Keywords'), order + len(parents), **kwargs
            )
        )


class _DelftPrefilterMixin:
    """Count facet topics with the Delft resource filters
    (filter_keywords{...} and collaborator groups) applied."""

    @classmethod
    def _prefilter_topics(cls, request):
        from delft.api import ResourceBaseViewSetWithKeywords

        filters = {
            k: vlist for k, vlist in request.query_params.lists()
            if k.startswith('filter{')
        }
        viewset = ResourceBaseViewSetWithKeywords(
            request=request, format_kwarg={}, kwargs=filters
        )
        viewset.initial(request)
        return get_visible_resources(
            queryset=viewset.filter_queryset(viewset.get_queryset()),
            user=request.user
        )


class DelftListFacetsView(_DelftPrefilterMixin, ListFacetsView):
    pass


class DelftGetFacetView(_DelftPrefilterMixin, GetFacetView):
    pass

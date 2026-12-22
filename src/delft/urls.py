# -*- coding: utf-8 -*-
#########################################################################
#
# Copyright (C) 2017 OSGeo
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.
#
#########################################################################

from django.conf.urls.i18n import i18n_patterns
from dynamic_rest import routers
from django.urls import include, re_path
from django.views.generic.base import RedirectView
from geonode.urls import urlpatterns

from delft.api import (
    GroupViewSetWithCount,
    HierarchicalKeywordAutocompleteByParent,
    HierarchicalKeywordViewSetByParent,
    ResourceBaseViewSetWithKeywords,
    DocumentViewSetWithProfile,
    UserFilerUrlAPI
)
from delft.facets import DelftGetFacetView, DelftListFacetsView
from delft.metadata.views import CollaboratorGroupsAutocomplete, KeywordsByParentAutocomplete


router = routers.DynamicRouter()
router.register(r'groups', GroupViewSetWithCount, 'group-profiles')
router.register(
    r'resources', ResourceBaseViewSetWithKeywords, 'base-resources'
)
router.register(r'documents', DocumentViewSetWithProfile, 'documents')
router.register(
    r'keywords', HierarchicalKeywordViewSetByParent, 'keywords'
)
# You can register your own urlpatterns here
urlpatterns = i18n_patterns(
    re_path(
        r'^admin/delft/sitepreferences/$',
        RedirectView.as_view(
            url='/admin/delft/sitepreferences/1/change/',
            permanent=False),
        name='preferences'
    ),
) + [
                  # TODO: collaborator groups in the metadata editor of GeoNode 5
                  #  (the metadata views of GeoNode 4 have been removed).
                  re_path('^groups/', include('delft.patch.groups.urls')),
                  re_path(
                      r'^api/v2/facets$',
                      DelftListFacetsView.as_view(),
                      name='list_facets'
                  ),
                  re_path(
                      r'^api/v2/facets/(?P<facet>[^/]+)$',
                      DelftGetFacetView.as_view(),
                      name='get_facet'
                  ),
                  re_path('^api/v2/', include(router.urls)),
                  re_path(
                      r'^autocomplete_hierachical_keyword_child/$',
                      HierarchicalKeywordAutocompleteByParent.as_view(),
                      name='autocomplete_hierachical_keyword_child',
                  ),
                  re_path(
                      r'^api/v2/metadata/autocomplete/delft-keywords/(?P<parent>[-\w]+)$',
                      KeywordsByParentAutocomplete.as_view(),
                      name='delft_metadata_autocomplete_keywords',
                  ),
                  re_path(
                      r'^api/v2/metadata/autocomplete/delft-collaborator-groups$',
                      CollaboratorGroupsAutocomplete.as_view(),
                      name='delft_metadata_autocomplete_collaborator_groups',
                  ),
                  re_path(
                      r'^user-filer-url/$',
                      UserFilerUrlAPI.as_view(),
                      name='user_filer_url',
                  ),
              ] + urlpatterns
urlpatterns += (
    re_path(r'^images/', include('filer.urls')),
)

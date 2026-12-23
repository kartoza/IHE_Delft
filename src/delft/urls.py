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
from geonode.urls import urlpatterns, url, include

from delft.views import document as document_views
from delft.views import metadata as metadata_views

from delft.api import (
    GroupViewSetWithCount,
    HierarchicalKeywordAutocompleteByParent,
    HierarchicalKeywordViewSetByParent,
    ResourceBaseViewSetWithKeywords,
    DocumentViewSetWithProfile,
    UserFilerUrlAPI
)


def trigger_error(request):
    """View for sentry debug."""
    division_by_zero = 1 / 0


router = routers.DynamicRouter()
router.register(r'groups', GroupViewSetWithCount, 'group-profiles')
router.register(
    r'resources', ResourceBaseViewSetWithKeywords, 'base-resources'
)
router.register(r'documents', DocumentViewSetWithProfile, 'documents')
router.register(
    r'keywords', HierarchicalKeywordViewSetByParent, 'keywords'
)
from django.views.generic.base import RedirectView

# You can register your own urlpatterns here
urlpatterns = i18n_patterns(
    url(r'sentry-debug/$', trigger_error),
    url(
        r'^admin/delft/sitepreferences/$',
        RedirectView.as_view(
            url='/admin/delft/sitepreferences/1/change/',
            permanent=False),
        name='preferences'
    ),
) + [
                  # Metadata views that also save collaborator groups
                  url(
                      r'^datasets/(?P<layername>[^/]*)/metadata$',
                      metadata_views.dataset_metadata,
                      name='dataset_metadata'
                  ),
                  url(
                      r'^datasets/(?P<layername>[^/]*)/metadata_advanced$',
                      metadata_views.dataset_metadata_advanced,
                      name='dataset_metadata_advanced'
                  ),
                  url(
                      r'^documents/(?P<docid>\d+)/metadata$',
                      metadata_views.document_metadata,
                      name='document_metadata'
                  ),
                  url(
                      r'^documents/(?P<docid>\d+)/metadata_advanced$',
                      metadata_views.document_metadata_advanced,
                      name='document_metadata_advanced'
                  ),
                  url(
                      r'^maps/(?P<mapid>[^/]+)/metadata$',
                      metadata_views.map_metadata,
                      name='map_metadata'
                  ),
                  url(
                      r'^maps/(?P<mapid>[^/]+)/metadata_advanced$',
                      metadata_views.map_metadata_advanced,
                      name='map_metadata_advanced'
                  ),
                  url(
                      r'^apps/(?P<geoappid>\d+)/metadata$',
                      metadata_views.geoapp_metadata,
                      name='geoapp_metadata'
                  ),
                  url(
                      r'^apps/(?P<geoappid>\d+)/metadata_advanced$',
                      metadata_views.geoapp_metadata_advanced,
                      name='geoapp_metadata_advanced'
                  ),
                  # Document link that supports HTTP Range
                  url(
                      r'^documents/(?P<docid>\d+)/link/?$',
                      document_views.document_link,
                      name='document_link'
                  ),
                  url('^groups/', include('delft.patch.groups.urls')),
                  url('^api/v2/', include(router.urls)),
                  url(
                      r'^autocomplete_hierachical_keyword_child/$',
                      HierarchicalKeywordAutocompleteByParent.as_view(),
                      name='autocomplete_hierachical_keyword_child',
                  ),
                  url(
                      r'^user-filer-url/$',
                      UserFilerUrlAPI.as_view(),
                      name='user_filer_url',
                  ),
              ] + urlpatterns
urlpatterns += (
    url(r'^images/', include('filer.urls')),
)

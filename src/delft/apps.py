# -*- coding: utf-8 -*-
#########################################################################
#
# Copyright (C) 2018 OSGeo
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
import os

from django.apps import AppConfig as BaseAppConfig

DETAILS_PANEL_FIELDS = (
    "license",
    "restriction_code_type",
    "edition",
    "maintenance_frequency",
    "raw_purpose",
    "raw_data_quality_statement",
    "spatial_representation_type",
)


def run_setup_hooks(*args, **kwargs):
    from django.conf import settings
    from .celeryapp import app as celeryapp

    LOCAL_ROOT = os.path.abspath(os.path.dirname(__file__))
    settings.TEMPLATES[0]["DIRS"].insert(
        0, os.path.join(LOCAL_ROOT, "templates")
    )

    if celeryapp not in settings.INSTALLED_APPS:
        settings.INSTALLED_APPS += (celeryapp,)

    # Fields of the Info tab of the details panel
    viewer_common = settings.REST_API_PRESETS.get("viewer_common", {}).get("include[]")
    if viewer_common is not None:
        for field in DETAILS_PANEL_FIELDS:
            if field not in viewer_common:
                viewer_common.append(field)


class AppConfig(BaseAppConfig):
    name = "delft"
    label = "delft"

    def ready(self):
        super(AppConfig, self).ready()
        run_setup_hooks()
        import delft.patch.hierachical_keywords
        import delft.signals

        # Groups of the metadata editor (as the steps of GeoNode 4)
        from geonode.metadata.manager import metadata_manager
        from delft.metadata.keywords import KeywordsHandler, HANDLER_ID as KEYWORDS_ID
        from delft.metadata.layout import LayoutHandler, LAYOUT_HANDLER_ORDER
        from delft.metadata.project import ProjectHandler, HANDLER_ID as PROJECT_ID
        # Fields of Delft: keyword per category (instead of hkeywords) and project
        metadata_manager.add_handler(KEYWORDS_ID, KeywordsHandler)
        metadata_manager.add_handler(PROJECT_ID, ProjectHandler)
        metadata_manager.add_handler('delft_layout', LayoutHandler, order=LAYOUT_HANDLER_ORDER)

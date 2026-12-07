"""Metadata views that also save the collaborator groups."""
import logging

from geonode.documents import views as document_views
from geonode.documents.models import Document
from geonode.geoapps import views as geoapp_views
from geonode.geoapps.models import GeoApp
from geonode.layers import views as dataset_views
from geonode.layers.models import Dataset
from geonode.maps import views as map_views
from geonode.maps.models import Map

from delft.collaborator_groups import (
    set_collaborator_groups,
    FIELD_NAME,
    FIELD_PRESENT_NAME,
)

logger = logging.getLogger(__name__)


def update_collaborator_groups(request, response, resource):
    """Save collaborator groups after a successful metadata POST."""
    if (
        request.method == "POST"
        and FIELD_PRESENT_NAME in request.POST
        and response.status_code < 400
        and resource
    ):
        try:
            set_collaborator_groups(resource, request.POST.getlist(FIELD_NAME))
        except Exception as e:
            logger.exception(e)
    return response


def _get_by_pk(model, pk):
    return model.objects.filter(pk=pk).first() if str(pk).isdigit() else None


def _get_dataset(layername):
    return (
        Dataset.objects.filter(alternate=layername).first()
        or Dataset.objects.filter(name=layername).first()
    )


def _get_map(mapid):
    return Map.objects.filter(urlsuffix=mapid).first() or _get_by_pk(Map, mapid)


# Datasets
def dataset_metadata(request, layername):
    response = dataset_views.dataset_metadata(request, layername)
    return update_collaborator_groups(request, response, _get_dataset(layername))


def dataset_metadata_advanced(request, layername):
    response = dataset_views.dataset_metadata_advanced(request, layername)
    return update_collaborator_groups(request, response, _get_dataset(layername))


# Documents
def document_metadata(request, docid):
    response = document_views.document_metadata(request, docid)
    return update_collaborator_groups(request, response, _get_by_pk(Document, docid))


def document_metadata_advanced(request, docid):
    response = document_views.document_metadata_advanced(request, docid)
    return update_collaborator_groups(request, response, _get_by_pk(Document, docid))


# Maps
def map_metadata(request, mapid):
    response = map_views.map_metadata(request, mapid)
    return update_collaborator_groups(request, response, _get_map(mapid))


def map_metadata_advanced(request, mapid):
    response = map_views.map_metadata_advanced(request, mapid)
    return update_collaborator_groups(request, response, _get_map(mapid))


# GeoApps
def geoapp_metadata(request, geoappid):
    response = geoapp_views.geoapp_metadata(request, geoappid)
    return update_collaborator_groups(request, response, _get_by_pk(GeoApp, geoappid))


def geoapp_metadata_advanced(request, geoappid):
    response = geoapp_views.geoapp_metadata_advanced(request, geoappid)
    return update_collaborator_groups(request, response, _get_by_pk(GeoApp, geoappid))

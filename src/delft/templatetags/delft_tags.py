import json
import os
from functools import lru_cache
from urllib.parse import urlencode

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from delft.collaborator_groups import (
    get_collaborator_group_choices, get_collaborator_groups
)
from delft.models import (
    RegionExtension, GroupProfileExtension
)
from geonode.base.models import HierarchicalKeyword, GroupProfile, ResourceBase

register = template.Library()


@register.simple_tag(takes_context=True)
def get_group_profiles(context):
    """Return group profiles keywords."""
    return GroupProfile.objects.filter(
        id__in=GroupProfileExtension.objects.filter(
            featured=True
        ).values_list('group_profile_id', flat=True)
    ).order_by('title')


@register.simple_tag(takes_context=True)
def collaborator_group_options(context, resource):
    """Return collaborator group choices with selected flag."""
    selected_ids = set(
        get_collaborator_groups(resource).values_list("id", flat=True)
    )
    return [
        {
            "id": group.id,
            "title": group.groupprofile.title,
            "selected": group.id in selected_ids,
        }
        for group in get_collaborator_group_choices().select_related(
            "groupprofile"
        )
    ]


@register.simple_tag(takes_context=True)
def collaborator_groups(context, resource):
    """Return group profiles of collaborator groups of a resource."""
    return GroupProfile.objects.filter(
        group__in=get_collaborator_groups(resource)
    ).order_by("title")


@register.simple_tag(takes_context=True)
def get_parent_keywords(context):
    """Return parent keywords."""
    return HierarchicalKeyword.objects.filter(depth=1, numchild__gte=1)


@register.simple_tag(takes_context=True)
def get_other_parent_keyword(context):
    """Return other children."""
    return {"slug": "_other", "name": "Keywords"}


@register.simple_tag(takes_context=True)
def get_keyword_children(context, keyword_slug):
    """Return keyword children."""
    try:
        keyword = HierarchicalKeyword.objects.get(slug=keyword_slug)
        return keyword.get_children().filter(
            hierarchicalkeywordextension__featured=True
        ).order_by(
            'hierarchicalkeywordextension__order', 'name'
        )
    except HierarchicalKeyword.DoesNotExist:
        return []


@register.simple_tag(takes_context=True)
def get_keyword_children_in_list(context, keyword_slug):
    """Return keyword children."""
    try:
        keyword = HierarchicalKeyword.objects.get(slug=keyword_slug)
        query = keyword.get_children()
    except HierarchicalKeyword.DoesNotExist:
        query = HierarchicalKeyword.objects.none()
    if keyword_slug == '_other':
        query = HierarchicalKeyword.objects.filter(depth=1, numchild=0)

    # For the default value
    default_values = HierarchicalKeyword.objects.none()
    if keyword_slug == 'phases':
        default_values = query.filter(name__iexact='Phase 3')

    return json.dumps({
        'children': list(query.values_list('name', flat=True)),
        'default_values': list(default_values.values_list('name', flat=True)),
    })


@register.simple_tag(takes_context=True)
def get_featured_regions(context):
    """Return featured regions."""
    regions = RegionExtension.objects.filter(
        featured=True
    ).order_by('order', 'region__name')
    return regions


@register.simple_tag(takes_context=True)
def get_featured_output(context):
    """Return featured output."""
    return ResourceBase.objects.filter(
        resourcebaseextension__featured=True
    ).order_by('resourcebaseextension__order', 'title')


@register.simple_tag(takes_context=True)
def metadata_regions(context, resource):
    """Return metadata regions."""

    parents = []
    regions = []
    for region in resource.regions.all():
        parents += [reg.code for reg in region.get_ancestors()]

    for region in resource.regions.all():
        if region.code not in parents:
            regions.append(
                [reg.name for reg in region.get_ancestors()] + [region.name]
            )
    return regions


@register.simple_tag(takes_context=True)
def replace_str(context, str, target_char, out_char):
    """Replace string."""
    return str.replace(target_char, out_char)


@register.simple_tag(takes_context=True)
def keywords(context, resource):
    """Return resource keywords in dict."""
    output = {}
    for keyword in resource.keywords.all():
        group_name = 'Keywords'
        parent = keyword.get_parent()
        if parent and parent.name:
            group_name = parent.name
        if group_name not in output:
            output[group_name] = []
        output[group_name].append(keyword)
    return output


@register.filter
def paragraphs(value):
    """Every non-empty line of a plain text as an (escaped) paragraph."""
    if not value:
        return ''
    lines = [line.strip() for line in str(value).splitlines()]
    return mark_safe(''.join(
        format_html('<p>{}</p>', line) for line in lines if line
    ))


def _catalogue_url(query):
    """Url of the catalogue (/all) filtered by query."""
    return '/all#/?' + urlencode(query)


@register.simple_tag
def metadata_info(resource):
    """Data of the metadata view (Info table of GeoNode 4 Delft).

    Regions are shown as hierarchy (parents are not repeated) and keywords
    are grouped by their parent (keyword category).
    """
    group_profile = GroupProfile.objects.filter(group=resource.group).first() if resource.group else None

    # Regions: "A -> B -> C", every region links to the filtered catalogue
    regions = list(resource.regions.all())
    parent_codes = {parent.code for region in regions for parent in region.get_ancestors()}
    region_rows = [
        [
            {'name': reg.name, 'url': _catalogue_url({'filter{regions.code.in}': reg.code})}
            for reg in [*region.get_ancestors(), region]
        ]
        for region in regions if region.code not in parent_codes
    ]

    # Keywords grouped by parent, "Keywords" for keywords without parent
    groups = {}
    for keyword in resource.keywords.all().order_by('name'):
        parent = keyword.get_parent()
        if parent and parent.name:
            key = (getattr(getattr(parent, 'hierarchicalkeywordextension', None), 'order', 0) or 0, parent.name)
            filter_key = f'filter_keywords{{{parent.slug}.slug.in}}'
        else:
            key = (-1, 'Keywords')
            filter_key = 'filter_keywords{_other.slug.in}'
        groups.setdefault(key, []).append(
            {'name': keyword.name, 'url': _catalogue_url({filter_key: keyword.slug})}
        )
    keyword_groups = [{'label': key[1], 'keywords': groups[key]} for key in sorted(groups)]

    # In 5.1 the contact roles (poc) are a list of users
    pocs = resource.poc or []
    if not isinstance(pocs, (list, tuple)):
        pocs = [pocs]
    try:
        maintenance_frequency = resource.maintenance_frequency_title().replace('Data', 'Output')
    except Exception:
        maintenance_frequency = resource.maintenance_frequency
    temporal_extent = ' - '.join(
        str(value) for value in [resource.temporal_extent_start, resource.temporal_extent_end] if value
    )
    return {
        'project': group_profile,
        'collaborators': collaborator_groups(None, resource),
        'regions': region_rows,
        'keyword_groups': keyword_groups,
        'resource_type_url': _catalogue_url({'f': resource.resource_type}),
        'pocs': [{'username': user.username, 'name': user.get_full_name() or user.username} for user in pocs],
        'maintenance_frequency': maintenance_frequency,
        'language': resource.language_title() if resource.language else None,
        'temporal_extent': temporal_extent,
    }


VERSIONS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'versions'
)


def _read_version_file(name):
    """Return the content of delft/versions/<name>, or '' if missing."""
    try:
        with open(os.path.join(VERSIONS_DIR, name)) as f:
            return f.read().strip()
    except OSError:
        return ''


@lru_cache(maxsize=None)
def get_delft_version():
    """Version from delft/versions: <version>-<first 5 chars of commit_hash>."""
    version = _read_version_file('version')
    commit_hash = _read_version_file('commit_hash')[:5]
    return '-'.join(filter(None, [version, commit_hash]))


@register.simple_tag(takes_context=True)
def delft_version(context):
    """Return version of delft."""
    return get_delft_version()

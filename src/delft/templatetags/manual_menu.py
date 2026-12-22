from avatar.templatetags.avatar_tags import avatar_url
from delft.utils import is_user_able_to_add
from django import template
from django.conf import settings
from geonode.base.models import Configuration

register = template.Library()


def _is_mobile_device(context):
    if context and 'request' in context:
        req = context['request']
        return req.user_agent.is_mobile
    return False


def _is_logged_in(context):
    if context and 'request' in context:
        req = context['request']
        return req.user.is_authenticated
    return False


def get_user_menu(context):
    """User menu of the navbar.

    Copied from geonode-mapstore-client 4.0.3 (get_menu_json.get_user_menu),
    the client of GeoNode 5 does not provide it anymore.
    """
    is_mobile = _is_mobile_device(context)
    try:
        user = context.get('request').user
    except AttributeError:
        user = None

    if not user or not user.is_authenticated:
        return [
            {
                "label": "Register",
                "type": "link",
                "href": "/account/signup/?next=/"
            } if (
                settings.ACCOUNT_OPEN_SIGNUP and
                not Configuration.load().read_only
            ) else None,
            {
                "label": "Sign in",
                "type": "link",
                "href": "/account/login/?next=/"
            },
        ]

    divider = {
        "type": "divider"
    }

    profile_link = {
        "type": "link",
        "href": user.get_absolute_url(),
        "label": "Profile"
    }

    logout = {
        "type": "link",
        "href": "/account/logout/?next=/",
        "label": "Log out"
    }

    if is_mobile:
        return [
            {
                "image": avatar_url(user),
                "type": "dropdown",
                "className": "gn-user-menu-dropdown",
                "items": [
                    profile_link,
                    divider,
                    logout
                ]
            }
        ]

    profile = {
        "image": avatar_url(user),
        "type": "dropdown",
        "className": "gn-user-menu-dropdown",
        "items": [
            profile_link,
            {
                "type": "link",
                "href": "/social/recent-activity",
                "label": "Recent activity"
            },
            {
                "type": "link",
                "href": "/all#/?f=favorite",
                "label": "Favorites"
            },
            {
                "type": "link",
                "href": "/messages/inbox/",
                "label": "Inbox"
            },
            divider,
        ]
    }
    general = [
        {
            "type": "link",
            "href": "/help/",
            "label": "Help"
        },
        divider,
        logout
    ]
    admin_only = [
        {
            "type": "link",
            "href": "/admin/",
            "label": "Admin"
        },
        {
            "type": "link",
            "href": "/geoserver/",
            "label": "GeoServer"
        },
        divider
    ] + general

    if user.is_superuser:
        profile['items'].extend(admin_only)
    else:
        profile['items'].extend(general)

    return [profile]


@register.simple_tag(
    takes_context=True, name='get_project_base_left_topbar_menu')
def get_project_base_left_topbar_menu(context):
    is_mobile = _is_mobile_device(context)
    is_logged_in = _is_logged_in(context)

    is_able_to_add = False
    try:
        user = context.get('request').user
        is_able_to_add = is_user_able_to_add(user)
    except AttributeError:
        pass
    return [
        {
            "label": 'Outputs',
            "type": "dropdown",
            "items": [
                {
                    "type": "link",
                    "href": "/all",
                    "label": "Search Outputs"
                },
                {
                    "type": "link",
                    "href": "/catalogue/#/upload/document",
                    "label": "Upload Output"
                } if is_logged_in and is_able_to_add else None,
            ]
        },
        {
            "type": "link",
            "href": "/geostories",
            "label": "Stories"
        },
        {
            "type": "link",
            "href": "/all#/?f=featured",
            "label": "Featured"
        },
        {
            "type": "link",
            "href": "/about",
            "label": "About"
        },
        {
            "type": "link",
            "href": "/groups/?categories__slug__in=phase-3",
            "label": "Project Profiles"
        }
    ]


@register.simple_tag(
    takes_context=True, name='get_project_base_right_topbar_menu')
def get_project_base_right_topbar_menu(context):
    try:
        user = context.get('request').user
    except AttributeError:
        user = None
    users = {
        "label": "Users",
        "type": "dropdown",
        "items": [
            {
                "type": "link",
                "href": "/people/",
                "label": "People"
            }
        ]
    }
    if user and user.is_authenticated and not Configuration.load().read_only:
        users['items'].extend([
            {
                "type": "divider"
            },
            {
                "type": "link",
                "href": "/invitations/geonode-send-invite/",
                "label": "Invite users"
            },
            {
                "type": "link",
                "href": "/admin/people/profile/add/",
                "label": "Add user"
            } if user.is_superuser else None,
            {
                "type": "link",
                "href": "/groups/create/",
                "label": "Create project profile"
            } if user.is_superuser else None,
        ])
    return [
        users
    ]


@register.simple_tag(takes_context=True)
def get_project_user_menu(context):
    profile = get_user_menu(context)
    try:
        user = context.get('request').user
    except AttributeError:
        user = None
    if user and user.is_authenticated:
        profile[0]['label'] = user.full_name_or_nick
        profile[0]['variant'] = 'primary'
    return profile

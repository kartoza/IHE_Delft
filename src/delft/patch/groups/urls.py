from delft.patch.groups.views import (
    group_member_remove, GroupActivityHasStoryView
)
from django.urls import re_path

urlpatterns = [  # '',
    re_path(
        r'^group/(?P<slug>[-\w]+)/member_remove/(?P<username>.+)$',
        group_member_remove,
        name='group_member_remove'
    ),
    re_path(r'^group/(?P<slug>[-\w]+)/activity/$',
        GroupActivityHasStoryView.as_view(), name='group_activity'),
]

from django.contrib.auth import views as auth_views
from django.urls import path

from . import fe_views, views

app_name = "journal"

urlpatterns = [
    path("accounts/login/", views.JournalLoginView.as_view(), name="login"),
    path("accounts/register/", views.RegisterView.as_view(), name="register"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("pending/", views.PendingApprovalView.as_view(), name="pending"),
    path("offline/", views.OfflineView.as_view(), name="offline"),
    path("manifest.webmanifest", views.ManifestView.as_view(), name="manifest"),
    path("sw.js", views.ServiceWorkerView.as_view(), name="sw"),
    path("categories/new/", views.CategoryCreateView.as_view(), name="category_create"),
    path("posts/new/", views.PostCreateView.as_view(), name="post_create"),
    path("post/<uuid:draft_uuid>/", views.PostDetailDraftView.as_view(), name="post_detail_draft"),
    path("post/<int:pk>/comment/", views.CommentCreateView.as_view(), name="comment_create"),
    path("post/<int:pk>/like/", views.ToggleLikeView.as_view(), name="post_like"),
    path("post/<int:pk>/", views.PostDetailPkView.as_view(), name="post_detail"),
    path("fe/drawer/", fe_views.FeDrawerView.as_view(), name="fe_drawer"),
    path("fe/posts/<int:pk>/edit/", fe_views.FePostEditFragmentView.as_view(), name="fe_post_edit"),
    path("fe/posts/<int:pk>/edit/save/", fe_views.FePostEditSaveView.as_view(), name="fe_post_edit_save"),
    path("fe/posts/<int:pk>/delete/", fe_views.FePostDeleteView.as_view(), name="fe_post_delete"),
    path("fe/posts/<int:pk>/status/", fe_views.FePostStatusCycleView.as_view(), name="fe_post_status"),
    path("fe/categories/create/", fe_views.FeCategoryCreateView.as_view(), name="fe_category_create"),
    path("fe/categories/<int:pk>/delete/", fe_views.FeCategoryDeleteView.as_view(), name="fe_category_delete"),
    path(
        "fe/users/<int:pk>/toggle-approved/",
        fe_views.FeUserToggleApprovedView.as_view(),
        name="fe_user_toggle",
    ),
    path(
        "fe/comments/<int:pk>/toggle-approved/",
        fe_views.FeCommentToggleApprovedView.as_view(),
        name="fe_comment_toggle",
    ),
    path("", views.PostListView.as_view(), name="home"),
]

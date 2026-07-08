from django.urls.conf import path
from . import views

urlpatterns = [
    path("", views.CommentListCreateView.as_view(), name="comment-list"),
    path("<int:pk>/", views.CommentDetailView.as_view(), name="comment-detail"),
    path("my-comments/", views.MyCommentView.as_view(), name="my-comments"),
]

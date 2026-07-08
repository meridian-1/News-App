from django.urls import path
from . import views

urlpatterns = [
    # Categories
    path("categories/", views.CategoryListCreateView.as_view(), name="category-list"),
    path('categories/<slug:slug>/', views.CategoryDetailView.as_view(), name='category-detail'),
    
    # Posts 
    path('my-posts/', views.MyPostView.as_view(), name='my-posts'),
    path('<slug:slug>', views.PostDetailView.as_view(), name='post-detail'),
    path('', views.PostListCreateView.as_view(), name='post-list'),
    path('pinned/', views.PinnedPostListView.as_view(), name='pinned-posts-only'),
    
    
    
    
]

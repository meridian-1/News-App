from django.shortcuts import render
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, filters
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes

# from rest_framework.decorators import
from django.db.models import Q, Count
from .models import Category, Post
from .serializers import (
    CategorySerializer,
    PostListSerialier,
    PostCreateUpdateSerializer,
    PostDetailSerializer,
)


class CategoryListCreateView(generics.ListCreateAPIView):
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "desc"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    def get_queryset(self):
        return Category.objects.with_posts_count()


class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    lookup_field = "slug"

    def get_queryset(self):
        return Category.objects.with_posts_count()


class PostListCreateView(generics.ListCreateAPIView):
    serializer_class = PostListSerialier
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = ["category", "author", "status"]
    search_fields = ["title", "content"]
    ordering_fields = ["created_at", "updated_at", "views_count", "title"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = Post.objects.select_related("author", "category")

        if not self.request.user.is_authenticated:
            queryset = queryset.filter(status="published")
        else:
            queryset = queryset.filter(
                Q(status="published") | Q(author=self.request.user)
            )

        ordering = self.request.query_params.get("ordering", "")
        show_pinned_first = not ordering or ordering in ["-created_at", "created_at"]

        if show_pinned_first:
            return Post.objects.get_posts_for_feed().filter(
                Q(status="published")
                | (
                    Q(author=self.request.user)
                    if self.request.user.is_authenticated
                    else Q()
                )
            )

        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PostCreateUpdateSerializer
        return PostListSerialier

    # Я не понимаю что жто зачем это вернусь потом чичас нет сил

    # def list(self, request, *args, **kwargs):
    #     response = super().list(request, *args, **kwargs)

    #     # Статистика закрепленных постов
    #     if hasattr(response, 'data') and 'results' in response.data:
    #         pinned_count = sum(1 for post in response.data['results'] if post.get('is_pinned', False))
    #         response.data['pinned_posts_count'] = pinned_count

    #     return response


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    serializer_class = PostDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Post.objects.select_related("author", "category")

    def get_serializer_class(self):
        if self.request.method in ["PUT", "PATCH"]:
            return PostCreateUpdateSerializer
        return PostDetailSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.increment_views()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class MyPostView(generics.ListAPIView):
    serializer_class = PostListSerialier
    permission_classes = [permissions.IsAuthenticated]
    # filter_backends = [DjangoFilterBackend, ]
    search_field = ['title', 'status']
    ordering_field = ['created_at', 'updated_at', 'title']
    ordering = ['-created_at']
    model = Post
    
    def get_queryset(self):
        return Post.objects.filter(
            author=self.request.user
        ).select_related('category', 'author')


class PinnedPostListView(generics.ListAPIView):
    serializer_class = PostListSerialier
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        return Post.objects.pinned_posts()


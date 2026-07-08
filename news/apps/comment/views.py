from django.shortcuts import render
from rest_framework import generics, permissions, filters
from .permissions import IsAuthorOreadOnly
from django_filters.rest_framework import DjangoFilterBackend
from .models import Comment

from .serializers import (
    CommentSerializer,
    CommentDetailSerializer,
    CommentCreateSerializer,
    CommentUpdateSerializer,
)


class CommentListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        return Comment.objects.filter(is_active=True).select_related(
            "author", "parent", "post"
        )

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CommentCreateSerializer
        return CommentSerializer


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthorOreadOnly]

    def get_queryset(self):
        return Comment.objects.filter(is_active=True).select_related("author", "post")

    def get_serializer_class(self):
        if self.request.method in ["PUT", "PATCH"]:
            return CommentUpdateSerializer
        return CommentDetailSerializer

    # РАЗОБРАТЬСЯ
    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()


class MyCommentView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CommentSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['post', 'parent', 'is_active']
    ordering_fields = ['created_at', 'updated_at']
    ordering = ['created_at']
    search_fields = ['content']
    
    def get_queryset(self):
        return Comment.objects.filter(author=self.request.user).select_related(
            "post", "parent"
        )

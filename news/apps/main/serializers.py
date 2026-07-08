from rest_framework import serializers
from unidecode import unidecode
from django.utils.text import slugify
from .models import Category, Post


class CategorySerializer(serializers.ModelSerializer):
    posts_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "desc", "posts_count", "created_at"]
        read_only_fields = ["created_at"]    

class PostListSerialier(serializers.ModelSerializer):
    author = serializers.StringRelatedField()
    pinned_info = serializers.SerializerMethodField()
    is_pinned = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "slug",
            "content",
            'category',
            "created_at",
            "updated_at",
            'author',
            "image",
            "status",
            "view_count",
            "comments_count",
            "is_pinned",
            "pinned_info",
        ]
        read_only_fields = ["slug", 'author', 'view_count']

    def get_pinned_info(self, obj):
        return obj.get_pinned_info()

    def get_is_pinned(self, obj):
        return obj.is_pinned()

    def get_comments_count(self, obj):
        return obj.comments.filter(is_active=True).count()
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Обрезаем контент для списка
        if "content" in data and len(data['content']) > 200:
            data['content'] = data['content'][:200] + '...'
        return data
    
class PostDetailSerializer(serializers.ModelSerializer):
    category_info = serializers.SerializerMethodField()
    author_info = serializers.SerializerMethodField()
    comments_count = serializers.ReadOnlyField()
    can_pin = serializers.SerializerMethodField()
    pinned_info = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "slug",
            "content",
            "image",
            "category",
            "category_info",
            "author",
            "author_info",
            "status",
            "created_at",
            "updated_at",
            "view_count",
            "comments_count",
            "is_pinned",
            "pinned_info",
            "can_pin",
        ]

    def get_category_info(self, obj):
        category = obj.category
        if obj.category:
            return {
                "name": category.name,
                "desc": category.desc,
                "posts_count": category.posts_count(),
            }
        return None

    def get_author_info(self, obj):
        author = obj.author
        return {
            "id": author.id,
            "username": author.username,
            "full_name": author.full_name,
            "avatar": author.avatar.url if author.avatar else None,
        }

    def get_pinned_info(self, obj):
        return obj.get_pinned_info()

    def get_can_pin(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return obj.can_be_pin_by(request.user)

class PostCreateUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания и обновления постов"""

    class Meta:
        model = Post
        fields = ["title", "content", "image", "category", "status"]

    def create(self, validated_data):
        validated_data["author"] = self.context["request"].user
        validated_data["slug"] = slugify(validated_data["title"])
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if "title" in validated_data:
            validated_data["slug"] = slugify(validated_data["title"])
        return super().update(instance, validated_data)

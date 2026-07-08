from django.contrib import admin
from .models import Category, Post, PinnedPost


class PinnedPostInline(admin.TabularInline):
    model = PinnedPost
    extra = 1
    fields = ("user", "pinned_at")
    raw_id_fields = ("user",)
    readonly_fields = ("pinned_at",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "posts_count", "created_at")
    list_filter = ("created_at",)
    search_fields = ("name", "desc")
    ordering = ("-created_at",)
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at",)


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "author",
        "category",
        "status",
        "is_pinned",
        "created_at",
        "view_count",
        "comments_count",
    )

    list_filter = ("status", "category", "created_at", "updated_at")
    search_fields = ("title", "content", "category__name", "author__username")
    prepopulated_fields = {"slug": ("title",)}
    ordering = ["-created_at"]
    readonly_fields = ("created_at", "updated_at", "view_count")
    raw_id_fields = ("author",)
    inlines = [PinnedPostInline]

    fieldsets = (
        (None, {"fields": ("title", "slug", "content", "image")}),
        ("Meta", {"fields": ("category", "author", "status")}),
        (
            "Statistics",
            {
                "fields": ("view_count", "created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("author", "category")


@admin.register(PinnedPost)
class PinnedPostAdmin(admin.ModelAdmin):
    list_display = ("post", "user", "pinned_at")
    list_filter = ("pinned_at",)
    search_fields = ("post__title", "user__username")
    raw_id_fields = ("user", "post")

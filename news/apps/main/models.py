from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode
from django.contrib.admin import display
from django.core.exceptions import ValidationError
from src import settings

from django.db.models import Case, When, Value, IntegerField, Exists, OuterRef, Count, Q, Subquery
from django.db.models.functions import Coalesce


class CategoryManager(models.Manager):
    def with_posts_count(self):
        posts_sq = (
            Post.objects.filter(
                category=OuterRef(
                    "pk" 
                ), 
                status="published",
            )
            .values("category")
            .annotate(cnt=Count("id"))
            .values("cnt")
        )
 
        return Category.objects.annotate(
            posts_count=Coalesce(
                Subquery(posts_sq), Value(0), output_field=IntegerField()
            )
        )

class Category(models.Model):
    objects = CategoryManager()
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    desc = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "categories"
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
        ]

    def __str__(self):
        return self.name

    @display(description="posts_count")
    def posts_count(self):
        return self.posts.count()

    def save(self, *args, **kwargs):
        self.slug = slugify(unidecode(self.name))
        super().save(*args, **kwargs)


class PostManager(models.Manager):
    def get_posts_for_feed(self):
        return (
            self.filter(status="published")
            .annotate(
                is_pinned=Exists(PinnedPost.objects.filter(post_id=OuterRef("pk"))),
                pin_order=Case(
                    When(is_pinned=True, then=Value(0)),
                    default=Value(1),
                    output_field=IntegerField(),
                ),
            )
            .order_by("pin_order", "-created_at")
        )
    
    def pinned_posts(self):
        from django.db.models.functions import Now
        return self.filter(
            pin_info__isnull=False,
            status='published',
            # Раскомментируй, когда добавите модель Subscription для User
            # pin_info__user__subscription__status='active',
            # pin_info__user__subscription__end_date__gt=Now(),
        ).select_related(
            'pin_info', 
            'pin_info__user',
            # 'pin_info__user__subscription
        ).order_by('pin_info__pinned_at')
    


class Post(models.Model):
    objects = PostManager()
    STATUS_CHOICES = [("draft", "Draft"), ("published", "Published")]
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    content = models.TextField()
    image = models.ImageField(upload_to="posts/", blank=True, null=True)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, related_name="posts"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="authored_posts",
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="draft")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    view_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "posts"
        verbose_name = "post"
        verbose_name_plural = "posts"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["-created_at"]),
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["category", "-created_at"]),
            models.Index(fields=["author", "-created_at"]),
        ]

    def __str__(self):
        return self.title

    # Вот это повторить разобрать что делает
    def save(self, *args, **kwargs):
        self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("post-detail", kwargs={"slug": self.slug})

    @display(description="Comments")
    def comments_count(self):
        return self.comments.filter(is_active=True).count()

    @display(description="Pinned", boolean=True)
    def is_pinned(self):
        return self.pin_info.exists()

    def can_be_pin_by(self, user):
        if not user or not user.authenticated:
            return False

        if self.author != user:
            return False

        if self.status != "published":
            return False

        # # У пользователя должна быть активная подписка
        # if not hasattr(user, 'subscription') or not user.subscription.is_active:
        #     return False

        return True

    def increment_views(self):
        self.view_count += 1
        self.save(update_fields=["view_count"])

    def get_pinned_info(self):
        if self.is_pinned():
            pin = self.pin_info.first()
            return {
                "is_pinned": True,
                "pinned_at": pin.pinned_at,
                "pinned_by": {
                    "id": pin.user.id,
                    "username": pin.user.username,
                    # 'has_active_subsritption'
                },
            }
        return {"is_pinned": False}

class PinnedPost(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pinned_post"
    )
    post = models.ForeignKey(
        Post, unique=True, on_delete=models.CASCADE, related_name="pin_info"
    )
    pinned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Для чего нужно Db_table
        db_table = "pinned_posts"
        verbose_name = "Pinned Post"
        verbose_name_plural = "Pinned Posts"
        ordering = ["pinned_at"]
        indexes = [
            models.Index(fields=["pinned_at"]),
        ]

    def __str__(self):
        return f"{self.user.username} pinned: {self.post.title}"

    def clean(self):
        if self.post.author != self.user:
            raise ValidationError("user can only pin their own posts")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

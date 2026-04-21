from uuid import uuid4

from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


class CustomUser(AbstractUser):
    is_approved = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Approved readers may view journal content.",
    )

    def save(self, *args, **kwargs):
        if self.is_staff or self.is_superuser:
            self.is_approved = True
        super().save(*args, **kwargs)


class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, db_index=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:140]
        super().save(*args, **kwargs)


class Post(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="posts",
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    draft_uuid = models.UUIDField(default=uuid4, unique=True, editable=False, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    excerpt = models.CharField(max_length=300, blank=True)
    body = models.TextField(help_text="HTML or Markdown-friendly plain text.")
    cover = models.ImageField(
        upload_to="covers/%Y/%m/",
        blank=True,
        null=True,
        help_text="Prefer WebP for best performance.",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="posts_authored",
    )
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = [F("published_at").desc(nulls_last=True), "-pk"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.status == self.Status.PUBLISHED and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        if self.status == self.Status.PUBLISHED:
            return reverse("journal:post_detail", kwargs={"pk": self.pk})
        return reverse("journal:post_detail_draft", kwargs={"draft_uuid": self.draft_uuid})

    @classmethod
    def visible_for(cls, user):
        qs = cls.objects.select_related("category", "author")
        if getattr(user, "is_staff", False):
            return qs
        if getattr(user, "is_approved", False) and user.is_authenticated:
            return qs.filter(Q(status=cls.Status.PUBLISHED) | Q(author=user))
        return qs.filter(status=cls.Status.PUBLISHED)


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    body = models.TextField(max_length=4000)
    is_approved = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Comment by {self.user_id} on {self.post_id}"


class Like(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="likes")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="likes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["post", "user"],
                name="unique_like_per_user_post",
            ),
        ]

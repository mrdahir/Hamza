from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.html import format_html

from .admin_forms import PostAdminForm
from .models import Category, Comment, CustomUser, Like, Post


@admin.register(CustomUser)
class CustomUserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "is_staff", "is_approved", "is_active")
    list_filter = ("is_staff", "is_approved", "is_active")
    search_fields = ("username", "email")
    ordering = ("username",)

    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Journal access", {"fields": ("is_approved",)}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "slug")

    def has_module_permission(self, request):
        return request.user.is_staff

    def has_add_permission(self, request):
        return request.user.is_staff

    def has_change_permission(self, request, obj=None):
        return request.user.is_staff

    def has_delete_permission(self, request, obj=None):
        return request.user.is_staff

    def has_view_permission(self, request, obj=None):
        return request.user.is_staff


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    form = PostAdminForm
    list_display = ("title", "status_badge", "category", "author", "published_at", "draft_uuid")
    list_filter = ("status", "category", "published_at")
    search_fields = ("title", "excerpt", "body", "slug")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("category", "author")
    date_hierarchy = "published_at"
    readonly_fields = ("draft_uuid",)
    fieldsets = (
        (
            "Lifecycle",
            {
                "fields": ("status",),
                "description": "Drafts use a private UUID URL; published posts use numeric URLs.",
            },
        ),
        (None, {"fields": ("title", "slug", "draft_uuid", "category", "author", "excerpt", "body", "cover")}),
        ("Dates", {"fields": ("published_at",)}),
    )

    class Media:
        css = {"all": ("journal/css/admin_post.css",)}

    @admin.display(description="Status")
    def status_badge(self, obj):
        colors = {
            Post.Status.DRAFT: ("#57534e", "#fafaf9", "Draft"),
            Post.Status.PUBLISHED: ("#14532d", "#dcfce7", "Published"),
            Post.Status.ARCHIVED: ("#78350f", "#fef3c7", "Archived"),
        }
        fg, bg, _ = colors.get(obj.status, ("#44403c", "#f5f5f4", obj.status))
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:9999px;font-size:11px;font-weight:600;'
            "color:{};background:{};border:1px solid rgba(0,0,0,.08);\">{}</span>",
            fg,
            bg,
            obj.get_status_display(),
        )

    def save_model(self, request, obj, form, change):
        if not obj.author_id:
            obj.author = request.user
        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("category", "author")

    def has_module_permission(self, request):
        return request.user.is_staff

    def has_add_permission(self, request):
        return request.user.is_staff

    def has_change_permission(self, request, obj=None):
        return request.user.is_staff

    def has_delete_permission(self, request, obj=None):
        return request.user.is_staff

    def has_view_permission(self, request, obj=None):
        return request.user.is_staff


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("post", "user", "is_approved", "created_at")
    list_filter = ("is_approved", "created_at")
    search_fields = ("body", "user__username")

    def has_module_permission(self, request):
        return request.user.is_staff

    def has_add_permission(self, request):
        return request.user.is_staff

    def has_change_permission(self, request, obj=None):
        return request.user.is_staff

    def has_delete_permission(self, request, obj=None):
        return request.user.is_staff

    def has_view_permission(self, request, obj=None):
        return request.user.is_staff


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("post", "user", "created_at")

    def has_module_permission(self, request):
        return request.user.is_staff

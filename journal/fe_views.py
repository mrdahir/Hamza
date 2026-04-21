"""
Superuser-only HTMX endpoints. Reuses ModelAdmin.get_form() for Post/Category (no duplicate form definitions).
Every mutating view verifies is_superuser server-side.
"""

from django.contrib import admin
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, ProtectedError
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views import View
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator

from .models import Category, Comment, CustomUser, Post


class SuperuserRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.is_superuser

    def handle_no_permission(self):
        raise Http404()


def _require_htmx(request):
    if request.headers.get("HX-Request") != "true":
        raise Http404()


def _post_admin_form_class(request, instance=None):
    ma = admin.site._registry[Post]
    return ma.get_form(request, instance, change=bool(instance and instance.pk))


def _category_admin_form_class(request, instance=None):
    ma = admin.site._registry[Category]
    return ma.get_form(request, instance, change=bool(instance and instance.pk))


@method_decorator(require_POST, name="dispatch")
class FePostDeleteView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        post.delete()
        if request.POST.get("fe_from") == "detail":
            r = HttpResponse(status=200)
            r["HX-Redirect"] = reverse("journal:home")
            return r
        return HttpResponse("")


@method_decorator(require_POST, name="dispatch")
class FePostStatusCycleView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    """Single control cycles draft → published → archived → draft."""

    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        order = [Post.Status.DRAFT, Post.Status.PUBLISHED, Post.Status.ARCHIVED]
        try:
            i = order.index(post.status)
        except ValueError:
            i = 0
        post.status = order[(i + 1) % len(order)]
        post.save()
        return render(
            request,
            "journal/fe/partials/status_badge.html",
            {"post": post},
        )


class FePostEditFragmentView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    def get(self, request, pk):
        _require_htmx(request)
        post = get_object_or_404(Post, pk=pk)
        FormClass = _post_admin_form_class(request, post)
        form = FormClass(instance=post)
        fe_next = request.GET.get("fe_next", "detail")
        if fe_next not in ("list", "detail"):
            fe_next = "detail"
        return render(
            request,
            "journal/fe/partials/post_form_fragment.html",
            {"form": form, "post": post, "fe_next": fe_next},
        )


@method_decorator(require_POST, name="dispatch")
class FePostEditSaveView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        FormClass = _post_admin_form_class(request, post)
        form = FormClass(request.POST, request.FILES, instance=post)
        fe_next = request.POST.get("fe_next", "detail")
        if fe_next not in ("list", "detail"):
            fe_next = "detail"
        if not form.is_valid():
            return render(
                request,
                "journal/fe/partials/post_form_fragment.html",
                {"form": form, "post": post, "fe_next": fe_next},
                status=422,
            )
        obj = form.save(commit=False)
        admin.site._registry[Post].save_model(request, obj, form, change=True)
        obj.refresh_from_db()
        if fe_next == "list":
            obj = (
                Post.objects.select_related("category", "author")
                .annotate(like_count=Count("likes", distinct=True))
                .get(pk=obj.pk)
            )
            return render(
                request,
                "journal/partials/_post_list_item.html",
                {"post": obj},
            )
        response = HttpResponse(status=200)
        response["HX-Redirect"] = obj.get_absolute_url()
        return response


class FeDrawerView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    """Single HTMX fragment: users, pending comments, categories (superuser moderation)."""

    def get(self, request):
        _require_htmx(request)
        categories = Category.objects.annotate(post_count=Count("posts")).order_by("name")
        users = CustomUser.objects.order_by("username")
        comments = (
            Comment.objects.filter(is_approved=False)
            .select_related("user", "post")
            .order_by("-created_at")[:50]
        )
        FormClass = _category_admin_form_class(request, None)
        category_form = FormClass()
        return render(
            request,
            "journal/fe/partials/drawer.html",
            {
                "categories": categories,
                "users": users,
                "comments": comments,
                "category_form": category_form,
            },
        )


@method_decorator(require_POST, name="dispatch")
class FeCategoryCreateView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    def post(self, request):
        FormClass = _category_admin_form_class(request, None)
        form = FormClass(request.POST)
        if not form.is_valid():
            return render(
                request,
                "journal/fe/partials/category_form_slot.html",
                {"form": form},
                status=422,
            )
        obj = form.save(commit=False)
        admin.site._registry[Category].save_model(request, obj, form, change=False)
        response = HttpResponse(status=204)
        response["HX-Trigger"] = '{"feDrawerRefresh": null}'
        return response


@method_decorator(require_POST, name="dispatch")
class FeCategoryDeleteView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    def post(self, request, pk):
        cat = get_object_or_404(Category, pk=pk)
        try:
            cat.delete()
        except ProtectedError:
            return render(
                request,
                "journal/fe/partials/category_error.html",
                {"message": "Remove or reassign posts in this category first."},
                status=409,
            )
        r = HttpResponse("")
        r["HX-Trigger"] = '{"feDrawerRefresh": null}'
        return r


@method_decorator(require_POST, name="dispatch")
class FeUserToggleApprovedView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    def post(self, request, pk):
        target = get_object_or_404(CustomUser, pk=pk)
        if target.pk == request.user.pk:
            return HttpResponseBadRequest("Cannot toggle your own account here.")
        target.is_approved = not target.is_approved
        target.save(update_fields=["is_approved"])
        return render(
            request,
            "journal/fe/partials/user_row.html",
            {"row_user": target},
        )


@method_decorator(require_POST, name="dispatch")
class FeCommentToggleApprovedView(LoginRequiredMixin, SuperuserRequiredMixin, View):
    def post(self, request, pk):
        c = get_object_or_404(Comment, pk=pk)
        c.is_approved = not c.is_approved
        c.save(update_fields=["is_approved"])
        if c.is_approved:
            return HttpResponse("")
        return render(
            request,
            "journal/fe/partials/comment_row.html",
            {"comment": c},
        )

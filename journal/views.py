from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView, redirect_to_login
from django.db.models import Count
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, FormView, ListView, TemplateView

from .forms import CategoryForm, CommentForm, CustomUserCreationForm, PostForm
from .models import Category, Like, Post


def _is_htmx(request):
    return request.headers.get("HX-Request") == "true"


def _ensure_post_access(post, user):
    if getattr(user, "is_staff", False):
        return post
    if post.status == Post.Status.PUBLISHED:
        return post
    if getattr(user, "is_approved", False) and post.author_id == user.id:
        return post
    raise Http404()


class CanAuthorMixin(UserPassesTestMixin):
    """Staff or approved readers may add categories and posts (in-app; admin still requires staff)."""

    def test_func(self):
        u = self.request.user
        return u.is_authenticated and (u.is_staff or getattr(u, "is_approved", False))

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect_to_login(self.request.get_full_path(), login_url=settings.LOGIN_URL)
        return redirect("journal:pending")


class JournalLoginView(LoginView):
    template_name = "journal/auth/login.html"
    redirect_authenticated_user = True


class RegisterView(FormView):
    template_name = "journal/auth/register.html"
    form_class = CustomUserCreationForm
    success_url = reverse_lazy("journal:pending")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("journal:home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(
            self.request,
            "Welcome — your account is pending approval from an administrator.",
        )
        return super().form_valid(form)


class PendingApprovalView(LoginRequiredMixin, TemplateView):
    template_name = "journal/pending.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("journal:login")
        if request.user.is_staff or request.user.is_approved:
            return redirect("journal:home")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["journal_nav_enabled"] = False
        return ctx


class CategoryCreateView(LoginRequiredMixin, CanAuthorMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = "journal/category_form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Category created — you can file new entries under it.")
        return response

    def get_success_url(self):
        return reverse_lazy("journal:home")


class PostCreateView(LoginRequiredMixin, CanAuthorMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = "journal/post_form.html"

    def dispatch(self, request, *args, **kwargs):
        if not Category.objects.exists():
            messages.info(request, "Add at least one category before creating posts.")
            return redirect("journal:category_create")
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kw = super().get_form_kwargs()
        kw["user"] = self.request.user
        return kw

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Entry saved.")
        return response

    def get_success_url(self):
        return self.object.get_absolute_url()


class PostListView(LoginRequiredMixin, ListView):
    model = Post
    context_object_name = "posts"
    template_name = "journal/post_list.html"
    partial_template_name = "journal/partials/_post_list.html"

    def get_queryset(self):
        qs = Post.visible_for(self.request.user).annotate(
            like_count=Count("likes", distinct=True),
        )
        category_slug = self.request.GET.get("category")
        if category_slug:
            qs = qs.filter(category__slug=category_slug)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["categories"] = Category.objects.all()
        ctx["active_category"] = self.request.GET.get("category") or ""
        return ctx

    def get_template_names(self):
        if _is_htmx(self.request):
            return [self.partial_template_name]
        return [self.template_name]


class PostDetailPkView(LoginRequiredMixin, DetailView):
    model = Post
    pk_url_kwarg = "pk"
    context_object_name = "post"
    template_name = "journal/post_detail.html"

    def get_queryset(self):
        return Post.objects.select_related("category", "author").annotate(
            like_count=Count("likes", distinct=True),
        )

    def get_object(self, queryset=None):
        post = super().get_object(queryset)
        return _ensure_post_access(post, self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        post = self.object
        ctx["categories"] = Category.objects.all()
        ctx["active_category"] = post.category.slug
        ctx["comments"] = post.comments.filter(is_approved=True).select_related("user")
        ctx["comment_form"] = CommentForm()
        ctx["user_liked"] = Like.objects.filter(post=post, user=self.request.user).exists()
        return ctx


class PostDetailDraftView(LoginRequiredMixin, DetailView):
    model = Post
    slug_field = "draft_uuid"
    slug_url_kwarg = "draft_uuid"
    context_object_name = "post"
    template_name = "journal/post_detail.html"

    def dispatch(self, request, *args, **kwargs):
        if getattr(request.user, "is_staff", False):
            return super().dispatch(request, *args, **kwargs)
        draft_uuid = kwargs.get("draft_uuid")
        post = get_object_or_404(Post.objects.filter(draft_uuid=draft_uuid))
        if post.author_id != request.user.id:
            raise Http404()
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return Post.objects.select_related("category", "author").annotate(
            like_count=Count("likes", distinct=True),
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        post = self.object
        ctx["categories"] = Category.objects.all()
        ctx["active_category"] = post.category.slug
        ctx["comments"] = post.comments.filter(is_approved=True).select_related("user")
        ctx["comment_form"] = CommentForm()
        ctx["user_liked"] = Like.objects.filter(post=post, user=self.request.user).exists()
        return ctx


class CommentCreateView(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        post = get_object_or_404(Post.objects.all(), pk=pk)
        _ensure_post_access(post, request.user)
        form = CommentForm(request.POST)
        if form.is_valid():
            c = form.save(commit=False)
            c.post = post
            c.user = request.user
            c.is_approved = False
            c.save()
            messages.info(
                request,
                "Comment submitted — it will appear after moderator approval.",
            )
        else:
            messages.error(request, "Could not save comment. Please check your text.")
        return redirect(post.get_absolute_url())


class ToggleLikeView(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        post = get_object_or_404(Post.objects.all(), pk=pk)
        _ensure_post_access(post, request.user)
        liked, _created = Like.objects.get_or_create(post=post, user=request.user)
        if not _created:
            liked.delete()
            liked_state = False
        else:
            liked_state = True
        if _is_htmx(request):
            count = post.likes.count()
            return render(
                request,
                "journal/partials/_like_button.html",
                {"post": post, "liked": liked_state, "like_count": count},
            )
        return redirect(post.get_absolute_url())


class OfflineView(TemplateView):
    template_name = "journal/offline.html"


class ManifestView(View):
    def get(self, request):
        payload = {
            "name": "Private Journal",
            "short_name": "Journal",
            "start_url": "/",
            "display": "standalone",
            "background_color": "#fafaf9",
            "theme_color": "#78350f",
            "icons": [],
        }
        import json

        return HttpResponse(
            json.dumps(payload),
            content_type="application/manifest+json",
        )


class ServiceWorkerView(View):
    def get(self, request):
        from pathlib import Path

        path = Path(__file__).resolve().parent / "static" / "journal" / "sw.js"
        if not path.is_file():
            return HttpResponse("// missing sw", content_type="application/javascript")
        return HttpResponse(
            path.read_text(encoding="utf-8"),
            content_type="application/javascript",
            headers={"Service-Worker-Allowed": "/"},
        )

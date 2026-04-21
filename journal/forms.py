from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils.text import slugify

from .models import Category, Comment, CustomUser, Post


def _next_unique_post_slug(title: str) -> str:
    base = (slugify(title) or "entry")[:220]
    candidate = base
    n = 2
    while Post.objects.filter(slug=candidate).exists():
        suffix = f"-{n}"
        candidate = f"{base[: 220 - len(suffix)]}{suffix}"
        n += 1
    return candidate


class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ("username",)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "slug")
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-stone-900 shadow-sm "
                    "focus:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500/30",
                }
            ),
            "slug": forms.TextInput(
                attrs={
                    "class": "w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-stone-900 shadow-sm "
                    "focus:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500/30",
                    "placeholder": "Optional — generated from name if empty",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False

    def clean(self):
        cleaned = super().clean()
        name = cleaned.get("name")
        if not name:
            return cleaned
        slug_in = (cleaned.get("slug") or "").strip()
        final = slug_in or slugify(name)[:140]
        if not final:
            raise forms.ValidationError("Use a name that includes letters or numbers so a URL slug can be created.")
        if Category.objects.filter(slug=final).exists():
            raise forms.ValidationError("A category with this slug already exists.")
        cleaned["slug"] = final
        return cleaned


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ("category", "title", "slug", "status", "excerpt", "body", "cover")
        widgets = {
            "category": forms.Select(
                attrs={
                    "class": "w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-stone-900 shadow-sm "
                    "focus:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500/30",
                }
            ),
            "title": forms.TextInput(
                attrs={
                    "class": "w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-stone-900 shadow-sm "
                    "focus:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500/30",
                }
            ),
            "slug": forms.TextInput(
                attrs={
                    "class": "w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-stone-900 shadow-sm "
                    "focus:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500/30",
                    "placeholder": "Optional — generated from title if empty",
                }
            ),
            "status": forms.RadioSelect(attrs={"class": "journal-status-radios flex flex-wrap gap-3"}),
            "excerpt": forms.Textarea(
                attrs={
                    "rows": 2,
                    "class": "w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-stone-900 shadow-sm "
                    "focus:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500/30",
                }
            ),
            "body": forms.Textarea(
                attrs={
                    "rows": 14,
                    "class": "w-full rounded-lg border border-stone-300 bg-white px-3 py-2 font-mono text-sm text-stone-900 shadow-sm "
                    "focus:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500/30",
                }
            ),
            "cover": forms.FileInput(
                attrs={
                    "class": "block w-full text-sm text-stone-600 file:mr-4 file:rounded-lg file:border-0 "
                    "file:bg-amber-100 file:px-4 file:py-2 file:text-sm file:font-medium file:text-amber-950",
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False
        self.fields["category"].queryset = Category.objects.order_by("name")
        if user and not user.is_staff:
            self.fields.pop("status", None)

    def clean_slug(self):
        slug = (self.cleaned_data.get("slug") or "").strip()
        if not slug:
            return ""
        qs = Post.objects.filter(slug=slug)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("That slug is already in use.")
        return slug

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.user and not getattr(obj, "author_id", None):
            obj.author = self.user
        if not (obj.slug or "").strip():
            obj.slug = _next_unique_post_slug(obj.title)
        if self.user and not self.user.is_staff:
            obj.status = Post.Status.DRAFT
        if commit:
            obj.save()
            self.save_m2m()
        return obj


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("body",)
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 4,
                    "class": "w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-stone-900 shadow-sm "
                    "focus:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500/30",
                    "placeholder": "Share a thoughtful note…",
                    "required": True,
                }
            ),
        }

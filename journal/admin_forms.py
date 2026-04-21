"""Model forms shared by Django admin and frontend superuser HTMX views."""

from django import forms

from .models import Post


class PostAdminForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = "__all__"
        widgets = {
            "status": forms.RadioSelect(attrs={"class": "journal-status-radios"}),
        }

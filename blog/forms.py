from django import forms
from django.utils.text import slugify

from .models import Comment, Post, Tag


class PostForm(forms.ModelForm):
    new_tags = forms.CharField(
        label="Новые теги",
        required=False,
        help_text="Через запятую, например: django, python",
        widget=forms.TextInput(attrs={"placeholder": "django, python"}),
    )

    class Meta:
        model = Post
        fields = ["title", "body", "tags", "is_published"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "body": forms.Textarea(attrs={"class": "form-control", "rows": 10}),
            "tags": forms.CheckboxSelectMultiple(),
            "is_published": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_tags"].widget.attrs.update({"class": "form-control"})

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 5:
            raise forms.ValidationError("Заголовок должен быть не короче 5 символов.")
        return title

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        if len(body) < 20:
            raise forms.ValidationError("Текст статьи слишком короткий (минимум 20 символов).")
        return body

    def save(self, commit=True):
        post = super().save(commit=commit)
        if commit:
            self._save_new_tags(post)
        return post

    def _save_new_tags(self, post):
        raw = self.cleaned_data.get("new_tags", "")
        for name in {t.strip().lower() for t in raw.split(",") if t.strip()}:
            tag = Tag.objects.filter(slug=slugify(name, allow_unicode=True)).first()
            if tag is None:
                tag = Tag.objects.create(name=name[:50])
            post.tags.add(tag)


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "placeholder": "Ваш комментарий…"}
            )
        }
        labels = {"body": ""}

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        if len(body) < 2:
            raise forms.ValidationError("Комментарий слишком короткий.")
        return body

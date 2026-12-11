from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CommentForm, PostForm
from .models import Comment, Post, Tag


class PostListView(ListView):
    """Список статей с поиском и фильтром по тегу."""

    model = Post
    template_name = "blog/post_list.html"
    context_object_name = "posts"
    paginate_by = 6

    def get_queryset(self):
        qs = (
            Post.objects.filter(is_published=True)
            .select_related("author")
            .prefetch_related("tags")
            .annotate(comments_count=Count("comments", distinct=True))
            .order_by("-created_at", "-pk")
        )
        tag = self.request.GET.get("tag")
        query = self.request.GET.get("q")
        if tag:
            qs = qs.filter(tags__slug=tag)
        if query:
            qs = qs.filter(Q(title__icontains=query) | Q(body__icontains=query))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["tags"] = (
            Tag.objects.annotate(posts_count=Count("posts", filter=Q(posts__is_published=True)))
            .filter(posts_count__gt=0)
            .order_by("name")
        )
        ctx["current_tag"] = self.request.GET.get("tag", "")
        ctx["query"] = self.request.GET.get("q", "")
        # Hero со статистикой показываем только на первой странице без фильтров
        ctx["show_hero"] = not (ctx["current_tag"] or ctx["query"]) and (
            ctx["page_obj"] is None or ctx["page_obj"].number == 1
        )
        if ctx["show_hero"]:
            ctx["site_stats"] = Post.objects.filter(is_published=True).aggregate(
                posts=Count("id", distinct=True),
                authors=Count("author", distinct=True),
                comments=Count("comments", distinct=True),
            )
        return ctx


class PostDetailView(DetailView):
    model = Post
    template_name = "blog/post_detail.html"
    context_object_name = "post"

    def get_queryset(self):
        qs = Post.objects.select_related("author").prefetch_related("tags", "comments__author")
        user = self.request.user
        if user.is_authenticated:
            # неопубликованные черновики видит только их автор
            return qs.filter(Q(is_published=True) | Q(author=user))
        return qs.filter(is_published=True)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["comment_form"] = CommentForm()
        return ctx


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = "blog/post_form.html"

    def form_valid(self, form):
        form.instance.author = self.request.user
        if form.cleaned_data.get("is_published"):
            messages.success(self.request, "Статья опубликована!")
        else:
            messages.info(self.request, "Черновик сохранён — он виден только вам в «Моих статьях».")
        return super().form_valid(form)


class AuthorRequiredMixin(UserPassesTestMixin):
    """Разрешает действие только автору объекта (защита от IDOR)."""

    def test_func(self):
        return self.get_object().author == self.request.user


class PostUpdateView(LoginRequiredMixin, AuthorRequiredMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = "blog/post_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Изменения сохранены.")
        return super().form_valid(form)


class PostDeleteView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView):
    model = Post
    template_name = "blog/post_confirm_delete.html"
    success_url = reverse_lazy("post_list")

    def form_valid(self, form):
        messages.success(self.request, "Статья удалена.")
        return super().form_valid(form)


class CommentCreateView(LoginRequiredMixin, CreateView):
    model = Comment
    form_class = CommentForm
    http_method_names = ["post"]

    def form_valid(self, form):
        post = get_object_or_404(Post, pk=self.kwargs["pk"], is_published=True)
        form.instance.post = post
        form.instance.author = self.request.user
        messages.success(self.request, "Комментарий добавлен.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Комментарий не добавлен: проверьте текст.")
        return redirect("post_detail", pk=self.kwargs["pk"])

    def get_success_url(self):
        return reverse("post_detail", kwargs={"pk": self.kwargs["pk"]})


class CommentUpdateView(LoginRequiredMixin, AuthorRequiredMixin, UpdateView):
    """Редактировать комментарий может только его автор."""

    model = Comment
    form_class = CommentForm
    template_name = "blog/comment_form.html"

    def get_queryset(self):
        return Comment.objects.select_related("post", "author")

    def form_valid(self, form):
        messages.success(self.request, "Комментарий обновлён.")
        return super().form_valid(form)

    def get_success_url(self):
        return f"{self.object.post.get_absolute_url()}#comment-{self.object.pk}"


class CommentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Comment
    template_name = "blog/comment_confirm_delete.html"

    def test_func(self):
        comment = self.get_object()
        user = self.request.user
        return comment.author == user or comment.post.author == user

    def form_valid(self, form):
        messages.success(self.request, "Комментарий удалён.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("post_detail", kwargs={"pk": self.object.post_id})


class DashboardView(LoginRequiredMixin, ListView):
    """Кабинет автора: все свои статьи, включая черновики, со статистикой.

    Queryset всегда ограничен request.user — чужие статьи сюда попасть не могут.
    """

    template_name = "blog/dashboard.html"
    context_object_name = "posts"
    paginate_by = 10
    STATUSES = {"published": True, "drafts": False}

    def get_base_queryset(self):
        return Post.objects.filter(author=self.request.user)

    def get_queryset(self):
        qs = (
            self.get_base_queryset()
            .prefetch_related("tags")
            .annotate(comments_count=Count("comments", distinct=True))
            .order_by("-created_at", "-pk")
        )
        status = self.request.GET.get("status")
        if status in self.STATUSES:
            qs = qs.filter(is_published=self.STATUSES[status])
        query = self.request.GET.get("q", "").strip()
        if query:
            qs = qs.filter(title__icontains=query)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["stats"] = self.get_base_queryset().aggregate(
            total=Count("id"),
            published=Count("id", filter=Q(is_published=True)),
            drafts=Count("id", filter=Q(is_published=False)),
        )
        ctx["comments_received"] = Comment.objects.filter(post__author=self.request.user).count()
        ctx["recent_comments"] = (
            Comment.objects.filter(post__author=self.request.user)
            .exclude(author=self.request.user)
            .select_related("author", "post")
            .order_by("-created_at")[:5]
        )
        ctx["status"] = self.request.GET.get("status", "")
        ctx["query"] = self.request.GET.get("q", "")
        return ctx

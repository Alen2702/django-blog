from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, UpdateView

from blog.models import Post

from .forms import ProfileForm, SignUpForm
from .models import Profile

User = get_user_model()


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy("post_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, "Добро пожаловать! Аккаунт создан.")
        return response


class ProfileDetailView(DetailView):
    model = User
    template_name = "accounts/profile_detail.html"
    context_object_name = "profile_user"
    slug_field = "username"
    slug_url_kwarg = "username"

    def get_queryset(self):
        return User.objects.select_related("profile").annotate(posts_total=Count("posts"))

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["posts"] = (
            Post.objects.filter(author=self.object, is_published=True)
            .prefetch_related("tags")
            .order_by("-created_at")
        )
        return ctx


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Редактировать можно только собственный профиль (pk не берётся из URL)."""

    form_class = ProfileForm
    template_name = "accounts/profile_form.html"

    def get_object(self, queryset=None):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile

    def get_success_url(self):
        messages.success(self.request, "Профиль обновлён.")
        return reverse("profile_detail", kwargs={"username": self.request.user.username})

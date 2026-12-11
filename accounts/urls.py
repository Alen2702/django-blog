from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("signup/", views.SignUpView.as_view(), name="signup"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/edit/", views.ProfileUpdateView.as_view(), name="profile_edit"),
    path("u/<str:username>/", views.ProfileDetailView.as_view(), name="profile_detail"),
]

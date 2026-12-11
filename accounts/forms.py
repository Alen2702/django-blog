from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Profile

User = get_user_model()


class SignUpForm(UserCreationForm):
    email = forms.EmailField(label="Email", required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "email"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "input")


class LoginForm(AuthenticationForm):
    """Стандартная форма входа Django со стилями дизайн-системы."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "input", "placeholder": "alice", "autocomplete": "username"}
        )
        self.fields["password"].widget.attrs.update(
            {"class": "input", "placeholder": "••••••••", "autocomplete": "current-password"}
        )


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["bio", "website"]
        widgets = {
            "bio": forms.Textarea(
                attrs={
                    "class": "input",
                    "rows": 4,
                    "maxlength": 500,
                    "data-counter": "bio-counter",
                    "placeholder": "Пара слов о себе: чем занимаетесь, о чём пишете…",
                }
            ),
            "website": forms.URLInput(attrs={"class": "input", "placeholder": "https://"}),
        }

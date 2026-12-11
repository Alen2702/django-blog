from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class SignUpTests(TestCase):
    def test_signup_page_loads(self):
        self.assertEqual(self.client.get(reverse("signup")).status_code, 200)

    def test_signup_creates_user_and_logs_in(self):
        resp = self.client.post(
            reverse("signup"),
            {
                "username": "newbie",
                "email": "new@example.com",
                "password1": "Str0ngPass!word",
                "password2": "Str0ngPass!word",
            },
        )
        self.assertRedirects(resp, reverse("post_list"))
        user = User.objects.get(username="newbie")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertTrue(user.profile)

    def test_duplicate_email_rejected(self):
        User.objects.create_user("old", email="dup@example.com", password="pass12345")
        resp = self.client.post(
            reverse("signup"),
            {
                "username": "other",
                "email": "DUP@example.com",
                "password1": "Str0ngPass!word",
                "password2": "Str0ngPass!word",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="other").exists())

    def test_password_mismatch_rejected(self):
        resp = self.client.post(
            reverse("signup"),
            {
                "username": "x1",
                "email": "x@example.com",
                "password1": "Str0ngPass!word",
                "password2": "different",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="x1").exists())


class LoginLogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("alice", password="pass12345")

    def test_login_ok(self):
        resp = self.client.post(reverse("login"), {"username": "alice", "password": "pass12345"})
        self.assertRedirects(resp, reverse("post_list"))

    def test_login_wrong_password(self):
        resp = self.client.post(reverse("login"), {"username": "alice", "password": "nope"})
        self.assertEqual(resp.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post(self):
        self.client.login(username="alice", password="pass12345")
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)


class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user("alice", password="pass12345")
        cls.bob = User.objects.create_user("bob", password="pass12345")

    def test_profile_page_public(self):
        resp = self.client.get(reverse("profile_detail", args=["alice"]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "alice")

    def test_unknown_profile_404(self):
        self.assertEqual(
            self.client.get(reverse("profile_detail", args=["ghost"])).status_code, 404
        )

    def test_edit_requires_login(self):
        self.assertEqual(self.client.get(reverse("profile_edit")).status_code, 302)

    def test_user_edits_only_own_profile(self):
        self.client.login(username="bob", password="pass12345")
        self.client.post(
            reverse("profile_edit"), {"bio": "Я Боб", "website": "https://bob.example.com"}
        )
        self.alice.profile.refresh_from_db()
        self.bob.profile.refresh_from_db()
        self.assertEqual(self.bob.profile.bio, "Я Боб")
        self.assertEqual(self.alice.profile.bio, "")

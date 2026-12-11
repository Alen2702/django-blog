from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from blog.models import Comment, Post, Tag

User = get_user_model()
BODY = "Достаточно длинный текст статьи для проверки API."


class ApiBase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user("alice", password="pass12345")
        cls.bob = User.objects.create_user("bob", password="pass12345")
        cls.admin = User.objects.create_superuser("root", "root@example.com", "pass12345")
        cls.tag = Tag.objects.create(name="django")
        cls.post = Post.objects.create(author=cls.alice, title="Статья Алисы", body=BODY)
        cls.draft = Post.objects.create(
            author=cls.alice, title="Черновик", body=BODY, is_published=False
        )

    def auth(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")


class TokenAuthTests(ApiBase):
    def test_obtain_token(self):
        resp = self.client.post(
            reverse("api_token"), {"username": "alice", "password": "pass12345"}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("token", resp.data)

    def test_wrong_credentials(self):
        resp = self.client.post(reverse("api_token"), {"username": "alice", "password": "bad"})
        self.assertEqual(resp.status_code, 400)


class PostApiTests(ApiBase):
    def test_list_public_hides_drafts(self):
        resp = self.client.get(reverse("post-list"))
        self.assertEqual(resp.status_code, 200)
        titles = [p["title"] for p in resp.data["results"]]
        self.assertEqual(titles, ["Статья Алисы"])

    def test_author_sees_own_draft(self):
        self.auth(self.alice)
        resp = self.client.get(reverse("post-list"))
        self.assertEqual(resp.data["count"], 2)

    def test_anonymous_cannot_create(self):
        resp = self.client.post(reverse("post-list"), {"title": "Новая статья", "body": BODY})
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_sets_author_from_token(self):
        self.auth(self.bob)
        resp = self.client.post(
            reverse("post-list"), {"title": "Статья Боба", "body": BODY, "tags": [self.tag.pk]}
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["author"], "bob")
        self.assertEqual(resp.data["tags"], [self.tag.pk])

    def test_cannot_spoof_author(self):
        self.auth(self.bob)
        resp = self.client.post(
            reverse("post-list"), {"title": "Статья Боба", "body": BODY, "author": "alice"}
        )
        self.assertEqual(resp.data["author"], "bob")

    def test_invalid_title_rejected(self):
        self.auth(self.bob)
        resp = self.client.post(reverse("post-list"), {"title": "abc", "body": BODY})
        self.assertEqual(resp.status_code, 400)

    def test_other_user_cannot_update(self):
        self.auth(self.bob)
        resp = self.client.patch(
            reverse("post-detail", args=[self.post.pk]), {"title": "Взлом статьи"}
        )
        self.assertEqual(resp.status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Статья Алисы")

    def test_other_user_cannot_delete(self):
        self.auth(self.bob)
        resp = self.client.delete(reverse("post-detail", args=[self.post.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_other_user_cannot_see_draft_by_id(self):
        self.auth(self.bob)
        resp = self.client.get(reverse("post-detail", args=[self.draft.pk]))
        self.assertEqual(resp.status_code, 404)

    def test_author_can_update_and_delete(self):
        self.auth(self.alice)
        url = reverse("post-detail", args=[self.post.pk])
        self.assertEqual(self.client.patch(url, {"title": "Новый заголовок"}).status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_list_query_count_is_constant(self):
        for i in range(6):
            p = Post.objects.create(author=self.bob, title=f"Пост номер {i}", body=BODY)
            p.tags.add(self.tag)
        with self.assertNumQueries(3):  # count + posts + tags prefetch
            self.client.get(reverse("post-list"))


class CommentApiTests(ApiBase):
    def test_create_comment(self):
        self.auth(self.bob)
        resp = self.client.post(reverse("comment-list"), {"post": self.post.pk, "body": "Отлично!"})
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(Comment.objects.get().author, self.bob)

    def test_cannot_comment_on_draft(self):
        self.auth(self.bob)
        resp = self.client.post(reverse("comment-list"), {"post": self.draft.pk, "body": "Привет"})
        self.assertEqual(resp.status_code, 403)

    def test_filter_by_post(self):
        other = Post.objects.create(author=self.bob, title="Другая статья", body=BODY)
        Comment.objects.create(post=self.post, author=self.bob, body="к первой")
        Comment.objects.create(post=other, author=self.alice, body="ко второй")
        resp = self.client.get(reverse("comment-list"), {"post": self.post.pk})
        self.assertEqual([c["body"] for c in resp.data["results"]], ["к первой"])

    def test_other_user_cannot_delete_comment(self):
        c = Comment.objects.create(post=self.post, author=self.alice, body="мой")
        self.auth(self.bob)
        self.assertEqual(
            self.client.delete(reverse("comment-detail", args=[c.pk])).status_code, 403
        )


class TagApiTests(ApiBase):
    def test_anyone_can_list_tags(self):
        resp = self.client.get(reverse("tag-list"))
        self.assertEqual(resp.status_code, 200)

    def test_regular_user_cannot_create_tag(self):
        self.auth(self.bob)
        self.assertEqual(self.client.post(reverse("tag-list"), {"name": "new"}).status_code, 403)

    def test_admin_can_create_tag(self):
        self.auth(self.admin)
        resp = self.client.post(reverse("tag-list"), {"name": "new"})
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["slug"], "new")


class BrowsableApiTests(ApiBase):
    def test_api_root_html_renders(self):
        resp = self.client.get("/api/", HTTP_ACCEPT="text/html")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/html", resp["Content-Type"])

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from blog.models import Comment, Post, Tag

User = get_user_model()
BODY = "Это достаточно длинный текст статьи для тестов представлений."


class BaseViewTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user("alice", password="pass12345")
        cls.bob = User.objects.create_user("bob", password="pass12345")
        cls.tag = Tag.objects.create(name="django")
        cls.post = Post.objects.create(author=cls.alice, title="Статья Алисы", body=BODY)
        cls.post.tags.add(cls.tag)
        cls.draft = Post.objects.create(
            author=cls.alice, title="Черновик Алисы", body=BODY, is_published=False
        )


class PostListViewTests(BaseViewTest):
    def test_list_shows_only_published(self):
        resp = self.client.get(reverse("post_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Статья Алисы")
        self.assertNotContains(resp, "Черновик Алисы")

    def test_filter_by_tag(self):
        other = Post.objects.create(author=self.bob, title="Без тегов тут", body=BODY)
        resp = self.client.get(reverse("post_list"), {"tag": self.tag.slug})
        self.assertContains(resp, "Статья Алисы")
        self.assertNotContains(resp, other.title)

    def test_search(self):
        Post.objects.create(author=self.bob, title="Про Docker", body=BODY)
        resp = self.client.get(reverse("post_list"), {"q": "Docker"})
        self.assertContains(resp, "Про Docker")
        self.assertNotContains(resp, "Статья Алисы")

    def test_no_n_plus_one_on_list(self):
        for i in range(8):
            p = Post.objects.create(author=self.bob, title=f"Пост номер {i}", body=BODY)
            p.tags.add(self.tag)
        with self.assertNumQueries(4):  # count + posts + tags prefetch + sidebar tags
            self.client.get(reverse("post_list"))


class PostDetailViewTests(BaseViewTest):
    def test_detail_ok(self):
        resp = self.client.get(self.post.get_absolute_url())
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Статья Алисы")

    def test_draft_hidden_from_anonymous(self):
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 404)

    def test_draft_hidden_from_other_users(self):
        self.client.login(username="bob", password="pass12345")
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 404)

    def test_draft_visible_to_author(self):
        self.client.login(username="alice", password="pass12345")
        self.assertEqual(self.client.get(self.draft.get_absolute_url()).status_code, 200)


class PostCreateTests(BaseViewTest):
    def test_anonymous_redirected_to_login(self):
        resp = self.client.get(reverse("post_create"))
        self.assertRedirects(resp, f"{reverse('login')}?next={reverse('post_create')}")

    def test_create_sets_author(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.post(
            reverse("post_create"),
            {
                "title": "Новая статья Боба",
                "body": BODY,
                "is_published": "on",
                "new_tags": "новости",
            },
        )
        post = Post.objects.get(title="Новая статья Боба")
        self.assertRedirects(resp, post.get_absolute_url())
        self.assertEqual(post.author, self.bob)
        self.assertEqual(list(post.tags.values_list("name", flat=True)), ["новости"])

    def test_create_invalid_shows_errors(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.post(reverse("post_create"), {"title": "abc", "body": "x"})
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Post.objects.filter(title="abc").exists())


class PostPermissionTests(BaseViewTest):
    """Защита от IDOR: чужую статью нельзя ни изменить, ни удалить по ID."""

    def test_anonymous_cannot_edit(self):
        resp = self.client.get(reverse("post_update", args=[self.post.pk]))
        self.assertEqual(resp.status_code, 302)

    def test_other_user_cannot_open_edit_form(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.get(reverse("post_update", args=[self.post.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_other_user_cannot_edit_by_post(self):
        self.client.login(username="bob", password="pass12345")
        self.client.post(
            reverse("post_update", args=[self.post.pk]),
            {"title": "Взломано!!!", "body": BODY},
        )
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Статья Алисы")

    def test_other_user_cannot_delete(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.post(reverse("post_delete", args=[self.post.pk]))
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_author_can_edit(self):
        self.client.login(username="alice", password="pass12345")
        self.client.post(
            reverse("post_update", args=[self.post.pk]),
            {"title": "Обновлённый заголовок", "body": BODY, "is_published": "on"},
        )
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Обновлённый заголовок")

    def test_author_can_delete(self):
        self.client.login(username="alice", password="pass12345")
        resp = self.client.post(reverse("post_delete", args=[self.post.pk]))
        self.assertRedirects(resp, reverse("post_list"))
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())


class CommentTests(BaseViewTest):
    def test_anonymous_cannot_comment(self):
        resp = self.client.post(reverse("comment_create", args=[self.post.pk]), {"body": "Привет"})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Comment.objects.count(), 0)

    def test_user_can_comment(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.post(
            reverse("comment_create", args=[self.post.pk]), {"body": "Классная статья"}
        )
        self.assertRedirects(resp, self.post.get_absolute_url())
        comment = Comment.objects.get()
        self.assertEqual((comment.author, comment.post), (self.bob, self.post))

    def test_invalid_comment_not_saved(self):
        self.client.login(username="bob", password="pass12345")
        self.client.post(reverse("comment_create", args=[self.post.pk]), {"body": ""})
        self.assertEqual(Comment.objects.count(), 0)

    def test_cannot_comment_on_draft(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.post(reverse("comment_create", args=[self.draft.pk]), {"body": "Привет"})
        self.assertEqual(resp.status_code, 404)

    def test_stranger_cannot_delete_comment(self):
        carol = User.objects.create_user("carol", password="pass12345")
        comment = Comment.objects.create(post=self.post, author=self.bob, body="Комментарий Боба")
        self.client.login(username="carol", password="pass12345")
        resp = self.client.post(reverse("comment_delete", args=[comment.pk]))
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())
        self.assertNotEqual(carol, comment.author)

    def test_comment_author_and_post_author_can_delete(self):
        c1 = Comment.objects.create(post=self.post, author=self.bob, body="Комментарий 1")
        c2 = Comment.objects.create(post=self.post, author=self.bob, body="Комментарий 2")
        self.client.login(username="bob", password="pass12345")
        self.client.post(reverse("comment_delete", args=[c1.pk]))
        self.client.login(username="alice", password="pass12345")
        self.client.post(reverse("comment_delete", args=[c2.pk]))
        self.assertEqual(Comment.objects.count(), 0)

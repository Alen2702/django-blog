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
        # count + статистика hero + теги-фильтр + posts + prefetch тегов — не зависит от N
        with self.assertNumQueries(5):
            self.client.get(reverse("post_list"))
        # со страницы поиска hero убран — на один запрос меньше
        with self.assertNumQueries(4):
            self.client.get(reverse("post_list"), {"q": "Пост"})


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


class HeroAndMessagesTests(BaseViewTest):
    def test_hero_with_stats_on_first_page(self):
        resp = self.client.get(reverse("post_list"))
        self.assertTrue(resp.context["show_hero"])
        self.assertEqual(resp.context["site_stats"]["posts"], 1)  # черновик не считается
        self.assertContains(resp, "data-bg-paths")

    def test_no_hero_when_filtering(self):
        resp = self.client.get(reverse("post_list"), {"tag": self.tag.slug})
        self.assertFalse(resp.context["show_hero"])
        self.assertNotIn("site_stats", resp.context)

    def test_draft_creation_message(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.post(
            reverse("post_create"), {"title": "Черновик Боба", "body": BODY}, follow=True
        )
        self.assertContains(resp, "Черновик сохранён")
        self.assertFalse(Post.objects.get(title="Черновик Боба").is_published)


class DashboardTests(BaseViewTest):
    url = reverse("dashboard")

    def test_requires_login(self):
        resp = self.client.get(self.url)
        self.assertRedirects(resp, f"{reverse('login')}?next={self.url}")

    def test_shows_own_posts_including_drafts(self):
        Post.objects.create(author=self.bob, title="Статья Боба", body=BODY)
        self.client.login(username="alice", password="pass12345")
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        titles = {p.title for p in resp.context["posts"]}
        self.assertEqual(titles, {"Статья Алисы", "Черновик Алисы"})
        self.assertNotContains(resp, "Статья Боба")  # чужие статьи не видны
        self.assertEqual(resp.context["stats"], {"total": 2, "published": 1, "drafts": 1})

    def test_status_filter(self):
        self.client.login(username="alice", password="pass12345")
        drafts = self.client.get(self.url, {"status": "drafts"}).context["posts"]
        self.assertEqual([p.title for p in drafts], ["Черновик Алисы"])
        published = self.client.get(self.url, {"status": "published"}).context["posts"]
        self.assertEqual([p.title for p in published], ["Статья Алисы"])

    def test_search_and_unknown_status_ignored(self):
        self.client.login(username="alice", password="pass12345")
        resp = self.client.get(self.url, {"q": "Черновик", "status": "hack"})
        self.assertEqual([p.title for p in resp.context["posts"]], ["Черновик Алисы"])

    def test_recent_comments_from_others(self):
        Comment.objects.create(post=self.post, author=self.bob, body="Отзыв Боба")
        Comment.objects.create(post=self.post, author=self.alice, body="Ответ автора")
        self.client.login(username="alice", password="pass12345")
        resp = self.client.get(self.url)
        self.assertEqual(resp.context["comments_received"], 2)
        self.assertEqual([c.body for c in resp.context["recent_comments"]], ["Отзыв Боба"])

    def test_empty_dashboard(self):
        self.client.login(username="bob", password="pass12345")
        self.assertContains(self.client.get(self.url), "У вас пока нет статей")


class CommentUpdateTests(BaseViewTest):
    def setUp(self):
        self.comment = Comment.objects.create(post=self.post, author=self.bob, body="Исходный")
        self.url = reverse("comment_update", args=[self.comment.pk])

    def test_author_can_edit(self):
        self.client.login(username="bob", password="pass12345")
        self.assertEqual(self.client.get(self.url).status_code, 200)
        resp = self.client.post(self.url, {"body": "Исправленный"})
        self.assertRedirects(resp, f"{self.post.get_absolute_url()}#comment-{self.comment.pk}")
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.body, "Исправленный")

    def test_post_author_cannot_edit_foreign_comment(self):
        """Автор статьи может удалить чужой комментарий, но не переписать его (IDOR)."""
        self.client.login(username="alice", password="pass12345")
        self.assertEqual(self.client.post(self.url, {"body": "Подмена"}).status_code, 403)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.body, "Исходный")

    def test_anonymous_redirected(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_invalid_body_shows_error(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.post(self.url, {"body": " "})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors)


class ErrorPagesTests(BaseViewTest):
    def test_custom_404(self):
        resp = self.client.get("/post/99999/")
        self.assertEqual(resp.status_code, 404)
        self.assertContains(resp, "Страница не найдена", status_code=404)

    def test_custom_403(self):
        self.client.login(username="bob", password="pass12345")
        resp = self.client.get(reverse("post_update", args=[self.post.pk]))
        self.assertContains(resp, "Доступ запрещён", status_code=403)


class HealthzTests(BaseViewTest):
    def test_healthz_ok(self):
        resp = self.client.get("/healthz/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok"})

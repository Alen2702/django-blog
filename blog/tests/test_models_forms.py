from django.contrib.auth import get_user_model
from django.test import TestCase

from blog.forms import CommentForm, PostForm
from blog.models import Comment, Post, Tag

User = get_user_model()

VALID_BODY = "Это достаточно длинный текст статьи для проверки формы."


class ModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("alice", password="pass12345")
        cls.post = Post.objects.create(author=cls.user, title="Первая статья", body=VALID_BODY)

    def test_tag_slug_generated_from_name(self):
        tag = Tag.objects.create(name="Django Tips")
        self.assertEqual(tag.slug, "django-tips")

    def test_tag_slug_supports_cyrillic(self):
        tag = Tag.objects.create(name="Питон")
        self.assertEqual(tag.slug, "питон")

    def test_post_str_and_absolute_url(self):
        self.assertEqual(str(self.post), "Первая статья")
        self.assertEqual(self.post.get_absolute_url(), f"/post/{self.post.pk}/")

    def test_post_tags_many_to_many(self):
        t1, t2 = Tag.objects.create(name="a1"), Tag.objects.create(name="b2")
        self.post.tags.add(t1, t2)
        self.assertEqual(self.post.tags.count(), 2)
        self.assertIn(self.post, t1.posts.all())

    def test_comment_deleted_with_post(self):
        Comment.objects.create(post=self.post, author=self.user, body="hello")
        self.post.delete()
        self.assertEqual(Comment.objects.count(), 0)

    def test_profile_created_automatically(self):
        self.assertTrue(hasattr(self.user, "profile"))


class PostFormTests(TestCase):
    def test_valid_form(self):
        form = PostForm(
            data={"title": "Нормальный заголовок", "body": VALID_BODY, "is_published": True}
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_short_title_rejected(self):
        form = PostForm(data={"title": "abc", "body": VALID_BODY})
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_short_body_rejected(self):
        form = PostForm(data={"title": "Нормальный заголовок", "body": "коротко"})
        self.assertFalse(form.is_valid())
        self.assertIn("body", form.errors)

    def test_new_tags_created_and_attached(self):
        user = User.objects.create_user("bob", password="pass12345")
        form = PostForm(
            data={
                "title": "Статья с тегами",
                "body": VALID_BODY,
                "new_tags": "Django, python , django",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        post = form.save(commit=False)
        post.author = user
        post.save()
        form.save_m2m()
        form._save_new_tags(post)
        self.assertEqual(sorted(post.tags.values_list("name", flat=True)), ["django", "python"])


class CommentFormTests(TestCase):
    def test_empty_comment_invalid(self):
        self.assertFalse(CommentForm(data={"body": ""}).is_valid())

    def test_too_short_comment_invalid(self):
        self.assertFalse(CommentForm(data={"body": " a "}).is_valid())

    def test_valid_comment(self):
        self.assertTrue(CommentForm(data={"body": "Отличная статья!"}).is_valid())

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from blog.models import Comment, Post, Tag


class SeedDemoCommandTests(TestCase):
    def test_creates_demo_data(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(get_user_model().objects.count(), 3)
        self.assertEqual(Post.objects.filter(is_published=True).count(), 7)
        self.assertEqual(Post.objects.filter(is_published=False).count(), 1)
        self.assertTrue(Tag.objects.filter(name="django").exists())
        self.assertGreater(Comment.objects.count(), 7)
        self.assertTrue(self.client.login(username="alice", password="demo12345"))

    def test_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        out = StringIO()
        call_command("seed_demo", stdout=out)
        self.assertIn("пропускаю", out.getvalue())
        self.assertEqual(Post.objects.count(), 8)

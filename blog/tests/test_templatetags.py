from django.contrib.auth import get_user_model
from django.template import Context, Template
from django.test import RequestFactory, SimpleTestCase

from blog.templatetags.ui import icon, initials


class IconTagTests(SimpleTestCase):
    def test_known_icon_renders_svg(self):
        html = icon("search", "size-5")
        self.assertIn("<svg", html)
        self.assertIn("lucide-search size-5", html)

    def test_unknown_icon_is_empty(self):
        self.assertEqual(icon("no-such-icon"), "")

    def test_css_is_escaped(self):
        self.assertNotIn('"><script>', icon("search", '"><script>'))


class FiltersTests(SimpleTestCase):
    def test_initials(self):
        self.assertEqual(initials(get_user_model()(username="alice")), "A")
        self.assertEqual(initials(""), "?")

    def test_query_transform_keeps_other_params(self):
        request = RequestFactory().get("/", {"q": "django", "page": "2"})
        tpl = Template("{% load ui %}{% query_transform page=3 %}")
        out = tpl.render(Context({"request": request}))
        self.assertIn("q=django", out)
        self.assertIn("page=3", out)

    def test_query_transform_removes_empty(self):
        request = RequestFactory().get("/", {"tag": "x"})
        tpl = Template('{% load ui %}{% query_transform tag="" %}')
        self.assertEqual(tpl.render(Context({"request": request})), "?")

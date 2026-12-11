from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from blog.models import Comment, Post, Tag

User = get_user_model()

DEMO_POSTS = [
    (
        "Почему я выбрал Django",
        "Django — «фреймворк с батарейками»: ORM, админка, формы и аутентификация "
        "уже встроены. В этой статье разбираю, как за вечер собрать рабочий прототип.",
        ["django", "python"],
    ),
    (
        "Docker для начинающих",
        "Контейнер — это изолированное окружение. Один Dockerfile и один "
        "docker-compose.yml заменяют длинную инструкцию «как поднять проект у себя».",
        ["docker", "devops"],
    ),
    (
        "REST API на DRF за 15 минут",
        "ModelViewSet и DefaultRouter дают полноценный CRUD почти без кода. "
        "Добавьте токен-аутентификацию — и API готово для мобильного приложения.",
        ["django", "api"],
    ),
    (
        "Как не словить N+1",
        "select_related и prefetch_related превращают сотни запросов в два-три. "
        "Проверяйте это тестами через assertNumQueries.",
        ["django", "orm"],
    ),
    (
        "GitHub Actions: первый пайплайн",
        "Линтер, тесты и сборка образа при каждом push — и вы больше не ломаете main.",
        ["ci", "devops"],
    ),
    (
        "Class-Based Views без магии",
        "ListView, DetailView, CreateView, UpdateView и DeleteView закрывают 90% задач CRUD. "
        "Разбираем, какие методы переопределять: get_queryset, get_context_data, form_valid "
        "и test_func для проверки прав.",
        ["django", "cbv"],
    ),
    (
        "ModelForm и валидация данных",
        "Методы clean_<поле> и clean() позволяют проверить данные до сохранения. "
        "Ошибки автоматически попадают в шаблон рядом с нужным полем.",
        ["django", "forms"],
    ),
]

COMMENTS = [
    "Полезная статья, спасибо!",
    "Как раз искал такое объяснение, сохранил в закладки.",
    "А можно продолжение про тестирование?",
]


class Command(BaseCommand):
    help = "Создаёт демо-данные: пользователей, теги, статьи и комментарии."

    def handle(self, *args, **options):
        if Post.objects.exists():
            self.stdout.write("Данные уже есть — пропускаю.")
            return

        users = []
        for name in ("alice", "bob", "carol"):
            user, _ = User.objects.get_or_create(
                username=name, defaults={"email": f"{name}@example.com"}
            )
            user.set_password("demo12345")
            user.save()
            users.append(user)
        users[0].profile.bio = "Пишу про Python и backend."
        users[0].profile.save()

        for i, (title, body, tag_names) in enumerate(DEMO_POSTS):
            post = Post.objects.create(author=users[i % len(users)], title=title, body=body)
            for name in tag_names:
                tag, _ = Tag.objects.get_or_create(name=name)
                post.tags.add(tag)
            for j in range(i % 3 + 1):
                Comment.objects.create(
                    post=post, author=users[(i + j + 1) % len(users)], body=COMMENTS[j]
                )

        Post.objects.create(
            author=users[0],
            title="Черновик: план статьи про Celery",
            body="Черновики видит только автор — в разделе «Мои статьи». "
            "Здесь будет разбор фоновых задач.",
            is_published=False,
        )

        self.stdout.write(
            self.style.SUCCESS("Готово. Демо-пользователи: alice / bob / carol, пароль: demo12345")
        )

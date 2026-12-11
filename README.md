# DjangoBlog — «Блог с сообществом»

Учебный проект по курсу «Backend-разработка на Django» (Задание 1: основы MTV и CBV).

**Функционал:** статьи (полный CRUD), теги (M2M), комментарии, профили авторов, регистрация/вход,
поиск и фильтр по тегам, пагинация, REST API с токен-аутентификацией, админка с фильтрами.

**Стек:** Django 6, Django REST Framework, PostgreSQL, Docker Compose, GitHub Actions (ruff + тесты + сборка образа).

## Запуск одной командой (Docker)

```bash
cp .env.example .env
docker compose up --build
```

Сайт: http://localhost:8000 · API: http://localhost:8000/api/ · Админка: http://localhost:8000/admin/

Дополнительно (в соседнем терминале):

```bash
docker compose exec web python manage.py createsuperuser   # администратор
docker compose exec web python manage.py seed_demo         # демо-данные (alice/bob/carol, пароль demo12345)
```

## Запуск без Docker (SQLite)

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                   # DB_HOST оставьте пустым
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Тесты, покрытие, линтер

```bash
python manage.py test                       # все тесты
coverage run manage.py test && coverage report   # покрытие (порог 70% задан в pyproject.toml)
ruff check .                                # линтер
python manage.py check --deploy             # проверка настроек безопасности
```

## Структура проекта

```
config/     настройки (секреты — через python-decouple из .env), urls
blog/       модели Tag/Post/Comment, CBV, ModelForm, админка, тесты
accounts/   Profile (OneToOne к User), регистрация, профили, тесты
api/        DRF: сериализаторы, ViewSet'ы, права доступа, тесты
templates/  шаблоны (Bootstrap 5)
```

## Модели (ER)

```
User 1──* Post *──* Tag
User 1──* Comment *──1 Post
User 1──1 Profile
```

## Безопасность

- Секреты и режим DEBUG вынесены в `.env` (`python-decouple`), `.env` в `.gitignore`.
- `LoginRequiredMixin` на создание/правку/удаление; изменять и удалять статью может **только автор**
  (`UserPassesTestMixin`) — IDOR проверен тестами (`blog/tests/test_views.py`, `api/tests.py`).
- Черновики видны только автору (в списке, в детальной странице и в API).
- Редактирование профиля берёт объект из `request.user`, а не из URL.
- Выход из аккаунта только через POST, во всех формах CSRF-токен.

## REST API

| Метод | URL | Описание |
|---|---|---|
| POST | `/api/token/` | получить токен (`username`, `password`) |
| GET/POST | `/api/posts/` | список / создание статьи |
| GET/PUT/PATCH/DELETE | `/api/posts/{id}/` | статья (изменять — только автор) |
| GET/POST | `/api/comments/?post={id}` | комментарии (фильтр по статье) |
| GET/POST | `/api/tags/` | теги (создавать — только администратор) |

Пример:

```bash
TOKEN=$(curl -s -X POST -d "username=alice&password=demo12345" http://localhost:8000/api/token/ | python -c "import sys,json;print(json.load(sys.stdin)['token'])")
curl -H "Authorization: Token $TOKEN" -d "title=Моя статья&body=Достаточно длинный текст статьи" http://localhost:8000/api/posts/
```

Browsable API доступен прямо в браузере: http://localhost:8000/api/

## Сценарий защиты (5 минут)

1. **Запуск (1 мин):** `docker compose up --build`, показать, что сайт открылся.
2. **UI (1.5 мин):** регистрация → создать статью с новым тегом → комментарий → поиск/фильтр по тегу → профиль.
3. **API/код (1.5 мин):** структура `blog/models.py`, `blog/views.py` (CBV), открыть `/api/` в браузере,
   получить токен, создать статью через API, показать 403 при попытке изменить чужую.
4. **DevOps и тесты (1 мин):** `python manage.py test` (зелёный), вкладка Actions с зелёным CI, `Dockerfile` и `docker-compose.yml`.

## Что проверяют по критериям

| Критерий | Где смотреть |
|---|---|
| Модели и связи | `blog/models.py`, `accounts/models.py` |
| CBV и формы | `blog/views.py`, `blog/forms.py` (валидация в `clean_*`) |
| Аутентификация, IDOR | `AuthorRequiredMixin`, тесты `PostPermissionTests` |
| REST API | `api/` (ModelViewSet, DefaultRouter, authtoken, IsAuthorOrReadOnly) |
| Тесты | `blog/tests/`, `accounts/tests/`, `api/tests.py` |
| Docker + CI | `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml` |
| Админка с фильтрами | `blog/admin.py` |

# DjangoBlog — «Блог с сообществом»

Учебный проект по курсу «Backend-разработка на Django» (**Задание 1: основы MTV и CBV**).

**Сайт:** https://django-blog-dob3.onrender.com · **API:** https://django-blog-dob3.onrender.com/api/ ·
**Проверка работоспособности:** https://django-blog-dob3.onrender.com/healthz/

Тестовые аккаунты: `alice`, `bob`, `carol` — пароль `demo12345`.
Бесплатный тариф Render «засыпает» после 15 минут без запросов — первое открытие занимает ~30–60 секунд.

**Функционал:** статьи (полный CRUD, черновики), теги (M2M), комментарии (создание, редактирование,
удаление), кабинет автора «Мои статьи», профили авторов, регистрация/вход, поиск и фильтр по тегам,
пагинация, REST API с токен-аутентификацией и Browsable API, админка с фильтрами, тёмная тема.

**Стек:** Django 6, Django REST Framework, PostgreSQL, Tailwind CSS (компоненты 21st.dev),
Docker Compose, GitHub Actions (ruff + тесты + check --deploy + docker smoke-тест), Render.

## Запуск одной командой (Docker)

```bash
cp .env.example .env        # для Docker поставьте в .env DEBUG=False и свой SECRET_KEY
docker compose up --build
```

Сайт: http://localhost:8000 · API: http://localhost:8000/api/ · Админка: http://localhost:8000/admin/

Демо-данные и администратор создаются автоматически, если в `.env` указать `SEED_DEMO=True`
и `DJANGO_SUPERUSER_USERNAME / _EMAIL / _PASSWORD`. Или вручную:

```bash
docker compose exec web python manage.py createsuperuser   # администратор
docker compose exec web python manage.py seed_demo         # демо-данные (alice/bob/carol, пароль demo12345)
```

## Запуск без Docker (SQLite)

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                   # DEBUG=True, DB_HOST и DATABASE_URL пустые
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Готовый CSS (`static/css/app.css`) лежит в репозитории, Node.js для запуска **не нужен**.
Он нужен только при изменении шаблонов/стилей:

```bash
npm install
npm run build:css      # или npm run watch:css во время разработки
```

## Тесты, покрытие, линтер

```bash
python manage.py test                             # 92 теста
coverage run manage.py test && coverage report    # покрытие ~97% (порог 70% в pyproject.toml)
ruff check . && ruff format --check .             # линтер и форматирование
python manage.py check --deploy                   # проверка настроек безопасности (с DEBUG=False)
```

## Структура проекта

```
config/     настройки (секреты — через python-decouple из .env), urls, /healthz/
blog/       модели Tag/Post/Comment, CBV, ModelForm, админка, template-теги UI, тесты
accounts/   Profile (OneToOne к User), регистрация, вход, профили, тесты
api/        DRF: сериализаторы, ViewSet'ы, права доступа, тесты
templates/  шаблоны Django (дизайн-система на компонентах 21st.dev)
frontend/   исходник Tailwind CSS (input.css) → static/css/app.css
static/     собранный CSS, JS (адаптация логики компонентов), шрифт Inter
```

## Модели (ER)

```
User 1──* Post *──* Tag
User 1──* Comment *──1 Post
User 1──1 Profile
```

## Страницы

| URL | Представление | Доступ |
|---|---|---|
| `/` | `PostListView` (ListView): hero, поиск, теги, пагинация | все |
| `/post/<id>/` | `PostDetailView` (DetailView) + комментарии | все (черновик — только автор) |
| `/post/new/` | `PostCreateView` (CreateView) | вошедшие |
| `/post/<id>/edit/`, `/delete/` | `PostUpdateView`, `PostDeleteView` | только автор |
| `/dashboard/` | `DashboardView` — «Мои статьи», черновики, статистика | только свои статьи |
| `/comment/<id>/edit/` | `CommentUpdateView` | только автор комментария |
| `/comment/<id>/delete/` | `CommentDeleteView` | автор комментария или статьи |
| `/accounts/signup/`, `/login/` | регистрация (CreateView), вход (LoginView) | все |
| `/accounts/u/<username>/` | профиль автора (DetailView) | все |
| `/accounts/profile/edit/` | редактирование своего профиля (UpdateView) | вошедшие |

## Дизайн: компоненты 21st.dev

Интерфейс собран из компонентов [21st.dev](https://21st.dev). Они написаны на React + Tailwind,
поэтому разметка и классы перенесены в Django-шаблоны, а интерактивность — на ванильный JS
(`static/js/app.js`). Django Forms, CSRF и серверная валидация работают как обычно.
Цвета, радиусы и шрифт — токены темы shadcn/ui (`tailwind.config.js`, `frontend/input.css`).

Эффекты адаптированы так, чтобы одинаково работать во всех браузерах (включая Safari на iPhone
и браузеры без аппаратного ускорения) и не перерисовывать страницу без нужды: линии Background
Paths двигаются целым слоем через `transform` и останавливаются вне экрана, подсветка Spotlight
Card считается относительно карточки, без масок и `background-attachment: fixed`, заголовок hero —
обычный текст без побуквенной анимации.

| Компонент 21st.dev | Где используется |
|---|---|
| `@kokonutd/background-paths` | hero главной, панель страниц входа/регистрации |
| `@serafimcloud/gradient-button` | главная кнопка hero («Написать статью» / «Стать автором») |
| `@jahed/spotlight-card` | карточки статей (главная, профиль) |
| `@AliFarooqDev/navbar` (navbar-login) | шапка сайта + мобильное меню |
| `@arihantcodes_1f7b8c4d/footer-section` | подвал сайта |
| `@ephraimduncan/login-2` | вход и регистрация |
| `@arunjdass/dashboard-sidebar` | боковое меню кабинета «Мои статьи» |
| `@arihantcodes_1f7b8c4d/data-table` | таблица статей в кабинете (табы-фильтры, бейджи статусов) |
| `@shadcn/dialog` | подтверждение удаления статьи и комментария |
| `@shadcn/button`, `input`, `card`, `avatar` | все формы, кнопки, карточки, аватары |

## Безопасность

- Секреты и режим DEBUG вынесены в `.env` (`python-decouple`), `.env` в `.gitignore`.
  При `DEBUG=False` без `SECRET_KEY` приложение не запускается.
- `LoginRequiredMixin` на создание/правку/удаление; изменять и удалять статью может **только автор**
  (`UserPassesTestMixin`) — IDOR проверен тестами (`blog/tests/test_views.py`, `api/tests.py`).
- Кабинет строит queryset только из `request.user`; комментарий редактирует только его автор.
- Черновики видны только автору (в списке, в детальной странице и в API).
- Редактирование профиля берёт объект из `request.user`, а не из URL.
- Выход из аккаунта только через POST, во всех формах CSRF-токен.
- Production: HTTPS-редирект, HSTS, Secure-cookie, `SECURE_PROXY_SSL_HEADER` для хостинга,
  `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `COOP`.
  `check --deploy` с HTTPS-настройками — 0 замечаний (проверяется в CI).
- Контейнер работает от непривилегированного пользователя, статика без внешних CDN.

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

## Публичное развёртывание (Render)

Проект опубликован: **https://django-blog-dob3.onrender.com** (Docker-образ из `Dockerfile`,
PostgreSQL на Render, регион Frankfurt, бесплатный тариф). Проверено по публичному URL:
HTTPS и HSTS, регистрация и вход, CRUD статей, комментарии, кабинет, 403 на чужие статьи
(в интерфейсе и в API), мобильная версия, тёмная тема.

Как развернуть свою копию: в репозитории есть `render.yaml` (Blueprint) — веб-сервис из
`Dockerfile` + PostgreSQL, оба на бесплатном тарифе.

1. Войти на https://render.com через GitHub.
2. **New → Blueprint** → выбрать репозиторий `django-blog` → **Apply**.
3. Render сам создаст базу, сгенерирует `SECRET_KEY`, подставит `DATABASE_URL`,
   выполнит миграции и заполнит демо-данные. По желанию задайте `DJANGO_SUPERUSER_PASSWORD`.
4. Сайт откроется по адресу вида `https://django-blog-xxxx.onrender.com`.

Бесплатный сервис «засыпает» после 15 минут без запросов — первое открытие занимает ~30–60 секунд.

## Сценарий защиты (5 минут)

1. **Запуск (1 мин):** открыть https://django-blog-dob3.onrender.com (заранее, чтобы сервис «проснулся»)
   или `docker compose up --build`; главная с hero.
2. **UI (1.5 мин):** регистрация → создать статью с новым тегом → комментарий, правка комментария →
   поиск/фильтр по тегу → «Мои статьи»: черновик, фильтры, удаление через диалог → тёмная тема, мобильная версия.
3. **Права и API (1.5 мин):** под другим пользователем открыть `/post/1/edit/` → 403;
   `/api/` в браузере, получить токен, создать статью через API, 403 на PATCH чужой.
   Код: `blog/models.py`, `blog/views.py` (CBV + миксины), `api/permissions.py`.
4. **DevOps и тесты (1 мин):** `python manage.py test` (92 теста, ~97%), вкладка Actions с зелёным CI,
   `Dockerfile` (multi-stage), `docker-compose.yml`, `render.yaml`.

## Что проверяют по критериям

| Критерий | Где смотреть |
|---|---|
| Модели и связи | `blog/models.py`, `accounts/models.py` |
| CBV и формы | `blog/views.py`, `blog/forms.py` (валидация в `clean_*`) |
| Аутентификация, IDOR | `AuthorRequiredMixin`, тесты `PostPermissionTests`, `CommentUpdateTests`, `DashboardTests` |
| REST API | `api/` (ModelViewSet, DefaultRouter, authtoken, IsAuthorOrReadOnly) |
| Тесты | `blog/tests/`, `accounts/tests/`, `api/tests.py` |
| Docker + CI | `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml` |
| Админка с фильтрами | `blog/admin.py` |
| Интерфейс | `templates/`, `frontend/input.css`, `static/js/app.js` |

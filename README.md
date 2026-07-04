# FastAPI Auth API

Небольшой API для тестового задания. Сделал регистрацию, вход по JWT, logout, мягкое удаление пользователя и простую проверку прав через роли.

## Что использовал

- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic
- JWT

## Как запустить

Создать виртуальное окружение и поставить зависимости:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Создать файл `.env` в корне проекта:

```env
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASS=postgres
DB_NAME=auth_app

SECRET_KEY=local-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Применить миграции и запустить проект:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Swagger будет здесь:

```text
http://127.0.0.1:8000/docs
```

## Тестовые пользователи

При первом запуске добавляются пользователи:

- `admin@example.com` / `admin12345`
- `user@example.com` / `user12345`

## Основные ручки

Auth:

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`
- `PATCH /auth/me`
- `DELETE /auth/me`

Admin:

- `/admin/roles`
- `/admin/elements`
- `/admin/rules`
- `POST /admin/users/{user_id}/roles`
- `DELETE /admin/users/{user_id}/roles/{role_id}`

Mock endpoints:

- `/business/products`
- `/business/orders`

## Коротко по логике

После login возвращается JWT. В токене есть id пользователя и id токена. При logout токен помечается как отозванный в базе.

Права хранятся в таблице `access_role_rules`. Есть права на свои записи и права на все записи. Для примера бизнес-данные сделаны моками в коде.
